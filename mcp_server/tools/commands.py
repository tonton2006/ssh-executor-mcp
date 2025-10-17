"""
SSH Command Execution Tools

Provides MCP tools for executing commands on remote hosts via SSH.
"""

from typing import Dict, Any
import paramiko

from ..config import settings
from ..utils.logger import get_logger
from ..utils.ssh_client import create_ssh_client, execute_command

logger = get_logger(__name__)


async def ssh_execute(
    host: str,
    command: str,
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None,
    timeout: int | None = None
) -> Dict[str, Any]:
    """
    Execute a command on a remote host via SSH.

    Args:
        host: Hostname or IP address
        command: Command to execute
        username: SSH username (optional if SSH_DEFAULT_USER is set)
        private_key_path: Path to SSH private key (optional if SSH_DEFAULT_KEY_PATH is set)
        password: SSH password (alternative to private_key_path)
        port: SSH port (defaults to 22)
        timeout: Command timeout in seconds

    Returns:
        Dictionary containing stdout, stderr, exit_code, and status
    """
    client = None
    try:
        client = create_ssh_client(
            host=host,
            username=username,
            private_key_path=private_key_path,
            password=password,
            port=port
        )

        result = execute_command(client, command, timeout)

        return {
            "status": "success" if result["exit_code"] == 0 else "failed",
            "host": host,
            "command": command,
            "stdout": result["stdout"],
            "stderr": result["stderr"],
            "exit_code": result["exit_code"]
        }

    except Exception as e:
        logger.error(f"Failed to execute command on {host}: {str(e)}")
        return {
            "status": "error",
            "host": host,
            "command": command,
            "error": str(e),
            "message": f"Failed to execute command: {str(e)}"
        }
    finally:
        if client:
            client.close()
            logger.debug(f"Closed SSH connection to {host}")


async def ssh_install_package(
    host: str,
    packages: list[str],
    package_manager: str = "apt",
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None
) -> Dict[str, Any]:
    """
    Install packages on a remote host using the specified package manager.

    Args:
        host: Hostname or IP address
        packages: List of package names to install
        package_manager: Package manager to use (apt, yum, dnf, pip, npm)
        username: SSH username
        private_key_path: Path to SSH private key
        password: SSH password
        port: SSH port

    Returns:
        Installation result with status and output
    """
    # Build install command based on package manager
    package_str = " ".join(packages)

    commands = {
        "apt": f"sudo apt-get update && sudo apt-get install -y {package_str}",
        "yum": f"sudo yum install -y {package_str}",
        "dnf": f"sudo dnf install -y {package_str}",
        "pip": f"pip install {package_str}",
        "pip3": f"pip3 install {package_str}",
        "npm": f"npm install -g {package_str}",
        "brew": f"brew install {package_str}"
    }

    if package_manager not in commands:
        return {
            "status": "error",
            "error": f"Unsupported package manager: {package_manager}",
            "message": f"Supported package managers: {', '.join(commands.keys())}"
        }

    command = commands[package_manager]

    logger.info(f"Installing packages on {host}: {packages}")

    return await ssh_execute(
        host=host,
        command=command,
        username=username,
        private_key_path=private_key_path,
        password=password,
        port=port
    )


async def ssh_run_script(
    host: str,
    script_content: str,
    interpreter: str = "bash",
    username: str | None = None,
    private_key_path: str | None = None,
    password: str | None = None,
    port: int | None = None
) -> Dict[str, Any]:
    """
    Run a script on a remote host via SSH.

    Args:
        host: Hostname or IP address
        script_content: Content of the script to run
        interpreter: Script interpreter (bash, python, python3, sh)
        username: SSH username
        private_key_path: Path to SSH private key
        password: SSH password
        port: SSH port

    Returns:
        Script execution result
    """
    # Create temporary script file and execute it
    # Using heredoc to avoid escaping issues
    command = f"{interpreter} << 'EOFSCRIPT'\n{script_content}\nEOFSCRIPT"

    logger.info(f"Running {interpreter} script on {host}")

    return await ssh_execute(
        host=host,
        command=command,
        username=username,
        private_key_path=private_key_path,
        password=password,
        port=port
    )
