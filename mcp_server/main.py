"""
FastMCP SSH Executor Server Entry Point

This module sets up the MCP server with FastAPI and streamable HTTP transport
for remote SSH command execution and file transfer.
"""

from fastmcp import FastMCP

from .config import settings
from .utils.logger import get_logger
from .tools import commands, file_transfer, system_info

# Initialize logger
logger = get_logger(__name__)

# Create FastMCP instance
mcp = FastMCP("ssh-executor")


# Health check tool
@mcp.tool()
async def health_check() -> str:
    """
    Health check endpoint to verify the MCP server is running.

    Returns:
        str: Health status message
    """
    return "SSH Executor MCP Server is healthy"


# Command Execution Tools
@mcp.tool()
async def ssh_execute(
    host: str,
    command: str,
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None,
    timeout: int | None = None,
    use_os_login: bool = True,
    project_id: str | None = None
):
    """
    Execute a command on a remote host via SSH.

    SSH Authentication Methods:
    1. OS Login (RECOMMENDED - default): IAM-based authentication using temporary SSH keys.
       - Set use_os_login=True (default)
       - No SSH keys or passwords needed from user
       - Service account automatically gets temporary credentials via OS Login API
       - Requires VM to have OS Login enabled and proper IAM permissions

    2. SSH Key/Password (Legacy): Traditional SSH authentication.
       - Set use_os_login=False
       - Provide username + private_key_path OR username + password

    Args:
        host: Hostname or IP address of the remote server
        command: Shell command to execute
        username: SSH username (only used if use_os_login=False)
        private_key_path: Path to SSH private key file (only used if use_os_login=False)
        password: SSH password (only used if use_os_login=False)
        port: SSH port number (defaults to 22)
        timeout: Command execution timeout in seconds (defaults to 300)
        use_os_login: Use Google Cloud OS Login for authentication (defaults to True)
        project_id: GCP project ID (optional, auto-detected if not provided)

    Returns:
        Execution result with stdout, stderr, exit code, status, and auth method
    """
    return await commands.ssh_execute(
        host=host,
        command=command,
        username=username,
        private_key_path=private_key_path,
        password=password,
        port=port,
        timeout=timeout,
        use_os_login=use_os_login,
        project_id=project_id
    )


@mcp.tool()
async def ssh_install_package(
    host: str,
    packages: list[str],
    package_manager: str = "apt",
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None,
    use_os_login: bool = True,
    project_id: str | None = None
):
    """
    Install packages on a remote host using the specified package manager.

    Uses Google Cloud OS Login by default for IAM-based authentication.
    Set use_os_login=False to use traditional SSH key/password authentication.

    Args:
        host: Hostname or IP address
        packages: List of package names to install (e.g., ["git", "python3-pip"])
        package_manager: Package manager to use - supported: apt, yum, dnf, pip, pip3, npm, brew
        username: SSH username (only used if use_os_login=False)
        private_key_path: Path to SSH private key (only used if use_os_login=False)
        password: SSH password (only used if use_os_login=False)
        port: SSH port
        use_os_login: Use Google Cloud OS Login for authentication (defaults to True)
        project_id: GCP project ID (optional, auto-detected if not provided)

    Returns:
        Installation result with status and command output
    """
    return await commands.ssh_install_package(
        host=host,
        packages=packages,
        package_manager=package_manager,
        username=username,
        private_key_path=private_key_path,
        password=password,
        port=port,
        use_os_login=use_os_login,
        project_id=project_id
    )


@mcp.tool()
async def ssh_run_script(
    host: str,
    script_content: str,
    interpreter: str = "bash",
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None,
    use_os_login: bool = True,
    project_id: str | None = None
):
    """
    Run a script on a remote host via SSH.

    Uses Google Cloud OS Login by default for IAM-based authentication.
    Set use_os_login=False to use traditional SSH key/password authentication.

    Args:
        host: Hostname or IP address
        script_content: Content of the script to execute
        interpreter: Script interpreter - supported: bash, sh, python, python3
        username: SSH username (only used if use_os_login=False)
        private_key_path: Path to SSH private key (only used if use_os_login=False)
        password: SSH password (only used if use_os_login=False)
        port: SSH port
        use_os_login: Use Google Cloud OS Login for authentication (defaults to True)
        project_id: GCP project ID (optional, auto-detected if not provided)

    Returns:
        Script execution result with stdout, stderr, and exit code
    """
    return await commands.ssh_run_script(
        host=host,
        script_content=script_content,
        interpreter=interpreter,
        username=username,
        private_key_path=private_key_path,
        password=password,
        port=port,
        use_os_login=use_os_login,
        project_id=project_id
    )


# File Transfer Tools
@mcp.tool()
async def ssh_upload_file(
    host: str,
    local_path: str,
    remote_path: str,
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None
):
    """
    Upload a file to a remote host via SFTP.

    Args:
        host: Hostname or IP address
        local_path: Path to the local file to upload
        remote_path: Destination path on the remote host
        username: SSH username
        private_key_path: Path to SSH private key
        password: SSH password
        port: SSH port

    Returns:
        Upload status with file size and confirmation
    """
    return await file_transfer.ssh_upload_file(
        host=host,
        local_path=local_path,
        remote_path=remote_path,
        username=username,
        private_key_path=private_key_path,
        password=password,
        port=port
    )


@mcp.tool()
async def ssh_download_file(
    host: str,
    remote_path: str,
    local_path: str,
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None
):
    """
    Download a file from a remote host via SFTP.

    Args:
        host: Hostname or IP address
        remote_path: Path to the file on the remote host
        local_path: Destination path for the downloaded file
        username: SSH username
        private_key_path: Path to SSH private key
        password: SSH password
        port: SSH port

    Returns:
        Download status with file size and confirmation
    """
    return await file_transfer.ssh_download_file(
        host=host,
        remote_path=remote_path,
        local_path=local_path,
        username=username,
        private_key_path=private_key_path,
        password=password,
        port=port
    )


@mcp.tool()
async def ssh_create_directory(
    host: str,
    remote_path: str,
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None,
    recursive: bool = True
):
    """
    Create a directory on a remote host.

    Args:
        host: Hostname or IP address
        remote_path: Path of the directory to create
        username: SSH username
        private_key_path: Path to SSH private key
        password: SSH password
        port: SSH port
        recursive: Create parent directories if needed (default: True)

    Returns:
        Directory creation status
    """
    return await file_transfer.ssh_create_directory(
        host=host,
        remote_path=remote_path,
        username=username,
        private_key_path=private_key_path,
        password=password,
        port=port,
        recursive=recursive
    )


# System Information Tools
@mcp.tool()
async def ssh_get_system_info(
    host: str,
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None
):
    """
    Get comprehensive system information from a remote host.

    Args:
        host: Hostname or IP address
        username: SSH username
        private_key_path: Path to SSH private key
        password: SSH password
        port: SSH port

    Returns:
        System information including OS, kernel, CPU, memory, disk, and uptime
    """
    return await system_info.ssh_get_system_info(
        host=host,
        username=username,
        private_key_path=private_key_path,
        password=password,
        port=port
    )


@mcp.tool()
async def ssh_check_disk_space(
    host: str,
    path: str = "/",
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None
):
    """
    Check disk space usage for a specific path on a remote host.

    Args:
        host: Hostname or IP address
        path: Path to check (defaults to root /)
        username: SSH username
        private_key_path: Path to SSH private key
        password: SSH password
        port: SSH port

    Returns:
        Disk space information in human-readable format
    """
    return await system_info.ssh_check_disk_space(
        host=host,
        path=path,
        username=username,
        private_key_path=private_key_path,
        password=password,
        port=port
    )


@mcp.tool()
async def ssh_list_processes(
    host: str,
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None
):
    """
    List top running processes on a remote host, sorted by memory usage.

    Args:
        host: Hostname or IP address
        username: SSH username
        private_key_path: Path to SSH private key
        password: SSH password
        port: SSH port

    Returns:
        List of top 20 processes by memory usage
    """
    return await system_info.ssh_list_processes(
        host=host,
        username=username,
        private_key_path=private_key_path,
        password=password,
        port=port
    )


if __name__ == "__main__":
    logger.info("Starting SSH Executor MCP server")

    # Run server with streamable HTTP transport on Cloud Run compatible settings
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8080)
