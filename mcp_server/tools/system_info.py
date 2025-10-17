"""
System Information Tools

Provides MCP tools for gathering system information from remote hosts.
"""

from typing import Dict, Any

from ..utils.logger import get_logger
from .commands import ssh_execute

logger = get_logger(__name__)


async def ssh_get_system_info(
    host: str,
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None
) -> Dict[str, Any]:
    """
    Get system information from a remote host.

    Args:
        host: Hostname or IP address
        username: SSH username
        private_key_path: Path to SSH private key
        password: SSH password
        port: SSH port

    Returns:
        System information including OS, kernel, CPU, memory, disk
    """
    # Build a comprehensive system info command
    command = r"""
    echo "=== OS INFO ==="
    cat /etc/os-release 2>/dev/null || echo "N/A"
    echo ""
    echo "=== KERNEL ==="
    uname -a
    echo ""
    echo "=== CPU INFO ==="
    lscpu | grep -E "Model name|CPU\(s\)|Thread|Core" || echo "N/A"
    echo ""
    echo "=== MEMORY ==="
    free -h
    echo ""
    echo "=== DISK USAGE ==="
    df -h
    echo ""
    echo "=== UPTIME ==="
    uptime
    """

    logger.info(f"Gathering system information from {host}")

    return await ssh_execute(
        host=host,
        command=command,
        username=username,
        private_key_path=private_key_path,
        password=password,
        port=port
    )


async def ssh_check_disk_space(
    host: str,
    path: str = "/",
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None
) -> Dict[str, Any]:
    """
    Check disk space usage for a specific path on a remote host.

    Args:
        host: Hostname or IP address
        path: Path to check disk space for (defaults to root /)
        username: SSH username
        private_key_path: Path to SSH private key
        password: SSH password
        port: SSH port

    Returns:
        Disk space information
    """
    command = f"df -h {path}"

    logger.info(f"Checking disk space on {host}:{path}")

    return await ssh_execute(
        host=host,
        command=command,
        username=username,
        private_key_path=private_key_path,
        password=password,
        port=port
    )


async def ssh_list_processes(
    host: str,
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None
) -> Dict[str, Any]:
    """
    List running processes on a remote host.

    Args:
        host: Hostname or IP address
        username: SSH username
        private_key_path: Path to SSH private key
        password: SSH password
        port: SSH port

    Returns:
        List of running processes
    """
    command = "ps aux --sort=-%mem | head -20"

    logger.info(f"Listing top processes on {host}")

    return await ssh_execute(
        host=host,
        command=command,
        username=username,
        private_key_path=private_key_path,
        password=password,
        port=port
    )
