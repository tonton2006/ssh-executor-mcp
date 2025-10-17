"""
SSH File Transfer Tools

Provides MCP tools for transferring files to/from remote hosts via SFTP.
"""

from typing import Dict, Any
from pathlib import Path
import paramiko

from ..config import settings
from ..utils.logger import get_logger
from ..utils.ssh_client import create_ssh_client

logger = get_logger(__name__)


async def ssh_upload_file(
    host: str,
    local_path: str,
    remote_path: str,
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None
) -> Dict[str, Any]:
    """
    Upload a file to a remote host via SFTP.

    Args:
        host: Hostname or IP address
        local_path: Path to local file to upload
        remote_path: Destination path on remote host
        username: SSH username
        private_key_path: Path to SSH private key
        password: SSH password
        port: SSH port

    Returns:
        Upload status and details
    """
    client = None
    sftp = None

    try:
        # Check if local file exists
        local_file = Path(local_path)
        if not local_file.exists():
            return {
                "status": "error",
                "error": f"Local file not found: {local_path}",
                "message": "Cannot upload non-existent file"
            }

        if not local_file.is_file():
            return {
                "status": "error",
                "error": f"Path is not a file: {local_path}",
                "message": "Can only upload files, not directories"
            }

        client = create_ssh_client(
            host=host,
            username=username,
            private_key_path=private_key_path,
            password=password,
            port=port
        )

        sftp = client.open_sftp()

        logger.info(f"Uploading {local_path} to {host}:{remote_path}")
        sftp.put(local_path, remote_path)

        # Get file size for confirmation
        file_size = local_file.stat().st_size

        return {
            "status": "success",
            "host": host,
            "local_path": local_path,
            "remote_path": remote_path,
            "file_size": file_size,
            "message": f"Successfully uploaded {local_path} to {host}:{remote_path}"
        }

    except Exception as e:
        logger.error(f"Failed to upload file to {host}: {str(e)}")
        return {
            "status": "error",
            "host": host,
            "local_path": local_path,
            "remote_path": remote_path,
            "error": str(e),
            "message": f"Failed to upload file: {str(e)}"
        }
    finally:
        if sftp:
            sftp.close()
        if client:
            client.close()


async def ssh_download_file(
    host: str,
    remote_path: str,
    local_path: str,
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None
) -> Dict[str, Any]:
    """
    Download a file from a remote host via SFTP.

    Args:
        host: Hostname or IP address
        remote_path: Path to file on remote host
        local_path: Destination path for downloaded file
        username: SSH username
        private_key_path: Path to SSH private key
        password: SSH password
        port: SSH port

    Returns:
        Download status and details
    """
    client = None
    sftp = None

    try:
        client = create_ssh_client(
            host=host,
            username=username,
            private_key_path=private_key_path,
            password=password,
            port=port
        )

        sftp = client.open_sftp()

        logger.info(f"Downloading {host}:{remote_path} to {local_path}")
        sftp.get(remote_path, local_path)

        # Get file size for confirmation
        file_size = Path(local_path).stat().st_size

        return {
            "status": "success",
            "host": host,
            "remote_path": remote_path,
            "local_path": local_path,
            "file_size": file_size,
            "message": f"Successfully downloaded {host}:{remote_path} to {local_path}"
        }

    except Exception as e:
        logger.error(f"Failed to download file from {host}: {str(e)}")
        return {
            "status": "error",
            "host": host,
            "remote_path": remote_path,
            "local_path": local_path,
            "error": str(e),
            "message": f"Failed to download file: {str(e)}"
        }
    finally:
        if sftp:
            sftp.close()
        if client:
            client.close()


async def ssh_create_directory(
    host: str,
    remote_path: str,
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None,
    recursive: bool = True
) -> Dict[str, Any]:
    """
    Create a directory on a remote host via SSH.

    Args:
        host: Hostname or IP address
        remote_path: Path to directory to create
        username: SSH username
        private_key_path: Path to SSH private key
        password: SSH password
        port: SSH port
        recursive: Create parent directories if they don't exist

    Returns:
        Directory creation status
    """
    from .commands import ssh_execute

    flag = "-p" if recursive else ""
    command = f"mkdir {flag} {remote_path}"

    logger.info(f"Creating directory on {host}: {remote_path}")

    return await ssh_execute(
        host=host,
        command=command,
        username=username,
        private_key_path=private_key_path,
        password=password,
        port=port
    )
