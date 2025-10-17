"""
SSH Client Utilities

Provides utilities for creating and managing SSH connections.
"""

import paramiko
from typing import Optional
from pathlib import Path

from ..config import settings
from .logger import get_logger

logger = get_logger(__name__)


def create_ssh_client(
    host: str,
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None,
    timeout: int | None = None
) -> paramiko.SSHClient:
    """
    Create and configure an SSH client connection.

    Args:
        host: Hostname or IP address to connect to
        username: SSH username (defaults to settings.ssh_default_user)
        private_key_path: Path to private key file (defaults to settings.ssh_default_key_path)
        password: SSH password (used if private_key_path not provided)
        port: SSH port (defaults to settings.ssh_default_port)
        timeout: Connection timeout in seconds (defaults to settings.ssh_timeout)

    Returns:
        Connected SSHClient instance

    Raises:
        paramiko.AuthenticationException: If authentication fails
        paramiko.SSHException: If SSH connection fails
        socket.error: If network connection fails
    """
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    # Use defaults from settings if not provided
    username = username or settings.ssh_default_user
    port = port or settings.ssh_default_port
    timeout = timeout or settings.ssh_timeout

    if not username:
        raise ValueError("SSH username must be provided either via parameter or SSH_DEFAULT_USER env var")

    logger.info(f"Connecting to {username}@{host}:{port}")

    # Prepare connection kwargs
    connect_kwargs = {
        "hostname": host,
        "username": username,
        "port": port,
        "timeout": timeout,
    }

    # Use private key if provided
    if private_key_path or settings.ssh_default_key_path:
        key_path = private_key_path or settings.ssh_default_key_path
        logger.debug(f"Using private key: {key_path}")

        key_path_obj = Path(key_path)
        if not key_path_obj.exists():
            raise FileNotFoundError(f"SSH key not found: {key_path}")

        # Try different key types
        try:
            pkey = paramiko.RSAKey.from_private_key_file(key_path)
        except paramiko.SSHException:
            try:
                pkey = paramiko.Ed25519Key.from_private_key_file(key_path)
            except paramiko.SSHException:
                try:
                    pkey = paramiko.ECDSAKey.from_private_key_file(key_path)
                except paramiko.SSHException:
                    pkey = paramiko.DSSKey.from_private_key_file(key_path)

        connect_kwargs["pkey"] = pkey
    elif password:
        logger.debug("Using password authentication")
        connect_kwargs["password"] = password
    else:
        raise ValueError("Either private_key_path or password must be provided")

    # Connect
    client.connect(**connect_kwargs)
    logger.info(f"Successfully connected to {host}")

    return client


def execute_command(
    client: paramiko.SSHClient,
    command: str,
    timeout: int | None = None
) -> dict[str, str | int]:
    """
    Execute a command on the remote host via SSH.

    Args:
        client: Connected SSH client
        command: Command to execute
        timeout: Command execution timeout in seconds (defaults to settings.command_timeout)

    Returns:
        Dictionary containing:
            - stdout: Standard output from the command
            - stderr: Standard error from the command
            - exit_code: Command exit code
    """
    timeout = timeout or settings.command_timeout

    logger.info(f"Executing command: {command}")

    stdin, stdout, stderr = client.exec_command(command, timeout=timeout)

    exit_code = stdout.channel.recv_exit_status()
    stdout_text = stdout.read().decode('utf-8')
    stderr_text = stderr.read().decode('utf-8')

    logger.debug(f"Command exit code: {exit_code}")

    return {
        "stdout": stdout_text,
        "stderr": stderr_text,
        "exit_code": exit_code
    }
