"""
OS Login Client Utilities

Provides utilities for using Google Cloud OS Login to generate temporary SSH keys
for service account authentication. This enables IAM-based SSH access without
manual key management.
"""

import os
import tempfile
import subprocess
import time
from pathlib import Path
from typing import Tuple, Optional
from datetime import datetime, timedelta

from google.cloud import oslogin_v1
from google.auth import default
from google.auth.transport.requests import Request

from .logger import get_logger

logger = get_logger(__name__)


class OSLoginClient:
    """
    Manages OS Login operations for service account SSH access.

    This client generates temporary SSH key pairs, registers them with OS Login,
    retrieves POSIX usernames, and cleans up keys after use.
    """

    def __init__(self, project_id: str | None = None):
        """
        Initialize the OS Login client.

        Args:
            project_id: GCP project ID (optional, will be detected from credentials if not provided)
        """
        self.project_id = project_id
        self.client = oslogin_v1.OsLoginServiceClient()
        self._service_account_email: Optional[str] = None

    def _get_service_account_email(self) -> str:
        """
        Get the service account email from Application Default Credentials.

        Returns:
            Service account email address

        Raises:
            ValueError: If service account email cannot be determined
        """
        if self._service_account_email:
            return self._service_account_email

        try:
            # Try to get from metadata server first (when running on Cloud Run)
            import requests
            try:
                response = requests.get(
                    'http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/email',
                    headers={'Metadata-Flavor': 'Google'},
                    timeout=2
                )
                if response.status_code == 200:
                    self._service_account_email = response.text.strip()
                    logger.info(f"Using service account from metadata: {self._service_account_email}")
                    return self._service_account_email
            except Exception as metadata_error:
                logger.debug(f"Could not get service account from metadata server: {metadata_error}")

            # Fallback to ADC credentials
            credentials, project = default()

            # Refresh credentials to ensure service_account_email is populated
            if not hasattr(credentials, 'service_account_email'):
                credentials.refresh(Request())

            if hasattr(credentials, 'service_account_email') and credentials.service_account_email:
                self._service_account_email = credentials.service_account_email
                logger.info(f"Using service account from ADC: {self._service_account_email}")
                return self._service_account_email

            raise ValueError("Could not determine service account email from metadata or ADC")

        except Exception as e:
            logger.error(f"Failed to get service account email: {str(e)}")
            raise ValueError(f"Failed to get service account email: {str(e)}")

    def generate_ssh_key_pair(self) -> Tuple[str, str, Path]:
        """
        Generate a temporary RSA SSH key pair.

        Returns:
            Tuple of (public_key_content, private_key_path, temp_dir_path)

        Note: Caller is responsible for cleaning up the temporary directory
        """
        # Create temporary directory for keys
        temp_dir = tempfile.mkdtemp(prefix='oslogin_ssh_')
        temp_dir_path = Path(temp_dir)

        private_key_path = temp_dir_path / 'id_rsa'
        public_key_path = temp_dir_path / 'id_rsa.pub'

        try:
            # Generate RSA key pair using ssh-keygen
            subprocess.run(
                [
                    'ssh-keygen',
                    '-t', 'rsa',
                    '-b', '2048',
                    '-f', str(private_key_path),
                    '-N', '',  # No passphrase
                    '-C', 'oslogin-temp-key'
                ],
                check=True,
                capture_output=True,
                text=True
            )

            # Read public key content
            with open(public_key_path, 'r') as f:
                public_key_content = f.read().strip()

            # Set secure permissions on private key
            os.chmod(private_key_path, 0o600)

            logger.debug(f"Generated SSH key pair in {temp_dir}")

            return public_key_content, str(private_key_path), temp_dir_path

        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to generate SSH key pair: {e.stderr}")
            # Clean up on failure
            self.cleanup_ssh_keys(temp_dir_path)
            raise RuntimeError(f"Failed to generate SSH key pair: {e.stderr}")
        except Exception as e:
            logger.error(f"Failed to generate SSH key pair: {str(e)}")
            self.cleanup_ssh_keys(temp_dir_path)
            raise

    def import_ssh_public_key(
        self,
        public_key: str,
        expiration_seconds: int = 300
    ) -> str:
        """
        Import an SSH public key for the service account via OS Login API.

        Args:
            public_key: SSH public key content (e.g., "ssh-rsa AAAA...")
            expiration_seconds: Key expiration time in seconds (default: 300 = 5 minutes)

        Returns:
            Fingerprint of the imported key

        Raises:
            RuntimeError: If key import fails
        """
        try:
            service_account_email = self._get_service_account_email()
            parent = f"users/{service_account_email}"

            # Calculate expiration timestamp (in microseconds)
            expiration_time = datetime.now() + timedelta(seconds=expiration_seconds)
            expiration_micros = int(expiration_time.timestamp() * 1_000_000)

            # Create import request and set SSH public key attributes
            request = oslogin_v1.ImportSshPublicKeyRequest()
            request.parent = parent
            request.ssh_public_key.key = public_key
            request.ssh_public_key.expiration_time_usec = expiration_micros

            # Import the key
            response = self.client.import_ssh_public_key(request=request)

            logger.info(
                f"Imported SSH public key for {service_account_email} "
                f"(expires in {expiration_seconds}s)"
            )

            # Wait for key propagation
            logger.debug("Waiting 5 seconds for key propagation...")
            time.sleep(5)

            # Get fingerprint from response
            if response.login_profile and response.login_profile.ssh_public_keys:
                first_key = list(response.login_profile.ssh_public_keys.values())[0]
                return first_key.fingerprint
            else:
                logger.warning("No fingerprint returned in response")
                return "imported"

        except Exception as e:
            logger.error(f"Failed to import SSH public key: {str(e)}")
            raise RuntimeError(f"Failed to import SSH public key: {str(e)}")

    def get_posix_username(self) -> str:
        """
        Get the POSIX username for the service account from OS Login.

        Returns:
            POSIX username (e.g., "sa_1234567890")

        Raises:
            RuntimeError: If username cannot be retrieved
        """
        try:
            service_account_email = self._get_service_account_email()
            name = f"users/{service_account_email}"

            request = oslogin_v1.GetLoginProfileRequest(name=name)
            login_profile = self.client.get_login_profile(request=request)

            if not login_profile.posix_accounts:
                raise RuntimeError("No POSIX accounts found for service account")

            # Get the first POSIX account (typically there's only one)
            username = login_profile.posix_accounts[0].username

            logger.info(f"POSIX username for {service_account_email}: {username}")

            return username

        except Exception as e:
            logger.error(f"Failed to get POSIX username: {str(e)}")
            raise RuntimeError(f"Failed to get POSIX username: {str(e)}")

    @staticmethod
    def cleanup_ssh_keys(temp_dir: Path) -> None:
        """
        Securely delete temporary SSH keys.

        Args:
            temp_dir: Path to the temporary directory containing keys
        """
        try:
            if temp_dir.exists():
                # Securely shred private key if it exists
                private_key_path = temp_dir / 'id_rsa'
                if private_key_path.exists():
                    try:
                        # Try to use shred for secure deletion
                        subprocess.run(
                            ['shred', '-u', '-n', '3', str(private_key_path)],
                            check=True,
                            capture_output=True
                        )
                        logger.debug("Securely deleted private key with shred")
                    except (subprocess.CalledProcessError, FileNotFoundError):
                        # Fallback to regular deletion if shred is not available
                        private_key_path.unlink()
                        logger.debug("Deleted private key (shred not available)")

                # Remove all other files and the directory
                for file_path in temp_dir.iterdir():
                    if file_path.is_file():
                        file_path.unlink()

                temp_dir.rmdir()
                logger.debug(f"Cleaned up temporary directory: {temp_dir}")

        except Exception as e:
            logger.warning(f"Failed to cleanup SSH keys in {temp_dir}: {str(e)}")


def create_oslogin_ssh_credentials(
    project_id: str | None = None,
    expiration_seconds: int = 300
) -> Tuple[str, str, Path]:
    """
    Create temporary SSH credentials using OS Login.

    This is a convenience function that:
    1. Generates an SSH key pair
    2. Imports the public key via OS Login API
    3. Returns the username and private key path

    Args:
        project_id: GCP project ID (optional)
        expiration_seconds: Key expiration time in seconds (default: 300)

    Returns:
        Tuple of (username, private_key_path, temp_dir_path)

    Note: Caller must cleanup temp_dir_path using OSLoginClient.cleanup_ssh_keys()

    Example:
        username, key_path, temp_dir = create_oslogin_ssh_credentials()
        try:
            # Use username and key_path for SSH connection
            client = create_ssh_client(host, username, key_path)
            # ... use SSH connection ...
        finally:
            OSLoginClient.cleanup_ssh_keys(temp_dir)
    """
    oslogin = OSLoginClient(project_id)

    # Generate temporary SSH key pair
    public_key, private_key_path, temp_dir = oslogin.generate_ssh_key_pair()

    try:
        # Import public key to OS Login
        oslogin.import_ssh_public_key(public_key, expiration_seconds)

        # Get POSIX username
        username = oslogin.get_posix_username()

        return username, private_key_path, temp_dir

    except Exception as e:
        # Cleanup on failure
        OSLoginClient.cleanup_ssh_keys(temp_dir)
        raise RuntimeError(f"Failed to create OS Login SSH credentials: {str(e)}")
