# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

SSH Executor is a Model Context Protocol (MCP) server built with FastMCP for executing commands and managing files on remote servers via SSH. It provides comprehensive tools for remote server management including command execution, package installation, file transfer, and system information gathering. The server runs on FastAPI and is deployed to Cloud Run with streamable HTTP transport.

## Deployment Information

**Production URL**: https://ssh-executor-1095712008495.us-central1.run.app
**Project**: ai-cloud-manager
**Region**: us-central1
**Access**: Unauthenticated (public)

> **Note for Team Members**: The deployment information above is specific to the original author's GCP project. When using this as a template, you'll run the server locally during development (`python -m mcp_server.main`) and can optionally deploy to your own GCP project by changing the `--project` flag in deployment commands. For local development, you don't need any GCP project at all.

## Development Environment Setup

### Initial Setup
```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment (optional - for default SSH settings)
cp .env.example .env
# Edit .env with SSH_DEFAULT_USER, SSH_DEFAULT_KEY_PATH, etc.
```

## Common Commands

### Running the Server Locally
```bash
# Start MCP server on http://localhost:8080
python -m mcp_server.main
```

### Testing
```bash
# Run all tests
pytest

# Run tests with coverage report
pytest --cov=mcp_server --cov-report=html

# Run specific test file
pytest tests/test_tools.py
```

### Code Quality
```bash
# Format code with black (required before committing)
black mcp_server/ tests/

# Lint with ruff
ruff check mcp_server/ tests/

# Type checking with mypy
mypy mcp_server/
```

### Cloud Run Deployment
```bash
# Deploy to Cloud Run (builds from Dockerfile automatically)
gcloud run deploy ssh-executor \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --project ai-cloud-manager

# Deploy with environment variables
gcloud run deploy ssh-executor \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --project ai-cloud-manager \
  --set-env-vars SSH_DEFAULT_USER=ubuntu,LOG_LEVEL=DEBUG

# View deployment logs
gcloud run services logs read ssh-executor --region us-central1 --project ai-cloud-manager
```

## Architecture

### Core Components

**FastMCP Integration** (`mcp_server/main.py`)
- Entry point that creates the FastMCP instance and registers all SSH tools
- Each MCP tool is registered via `@mcp.tool()` decorator
- Tools are async functions that delegate to service modules
- Server runs with streamable HTTP transport on port 8080 for Cloud Run compatibility

**Configuration Management** (`mcp_server/config.py`)
- Pydantic Settings-based configuration loaded from environment variables
- Optional settings for SSH defaults: `SSH_DEFAULT_USER`, `SSH_DEFAULT_KEY_PATH`, `SSH_DEFAULT_PORT`
- Connection timeouts: `SSH_TIMEOUT` (connection), `COMMAND_TIMEOUT` (execution)
- All settings are optional - can be overridden per-tool call
- Reads from `.env` file for local development

**Tool Modules** (`mcp_server/tools/`)
- `commands.py`: Command execution, package installation, script running
- `file_transfer.py`: SFTP file upload/download, directory creation
- `system_info.py`: System information gathering (OS, CPU, memory, disk, processes)
- Each module exports async functions that main.py wraps with @mcp.tool()

**Utilities** (`mcp_server/utils/`)
- `ssh_client.py`: Paramiko SSH client creation, connection management, command execution
- `logger.py`: Centralized logging with configurable levels

### Data Flow Pattern

1. MCP client calls tool via streamable HTTP transport
2. FastMCP routes to registered tool function in main.py
3. Tool function delegates to service module (commands/file_transfer/system_info)
4. Service module creates SSH client using utils.ssh_client
5. SSH client executes command/operation on remote host via Paramiko
6. Service module returns structured dict response
7. FastMCP serializes and streams response back to client

### SSH Authentication Pattern

Tools support three authentication methods in priority order:
1. **Private Key**: Uses `private_key_path` parameter or `SSH_DEFAULT_KEY_PATH` env var
2. **Password**: Uses `password` parameter if provided
3. **Defaults**: Falls back to env var defaults for user/key

The `create_ssh_client()` function handles key type detection (RSA, Ed25519, ECDSA, DSS) automatically.

### Connection Management

Each tool call creates a new SSH connection and closes it after completion. This ensures:
- No persistent connection state to manage
- Clean separation between operations
- Automatic cleanup on errors
- Cloud Run compatibility (stateless)

## Important Patterns

### Adding New SSH Tools

1. Create async function in appropriate service module (commands.py, file_transfer.py, or system_info.py)
2. Add corresponding @mcp.tool() decorated function in main.py that calls your service function
3. Include comprehensive docstring - this becomes the tool's description in MCP
4. Accept optional `username`, `private_key_path`, `password`, `port` parameters
5. Return structured dict with `status` field for error handling
6. Always close SSH client in finally block

### Error Handling Convention

Service functions return dict with status field:
```python
{
    "status": "success" | "failed" | "error",
    "host": "hostname",
    # ... operation-specific fields
    "error": "error message"  # only present on error
}
```

For command execution, include `stdout`, `stderr`, and `exit_code`. Tools should not raise exceptions to client - catch and return error status instead.

### Async Pattern

All tool functions are async for FastMCP compatibility. Paramiko SSH operations are synchronous but wrapped in async functions. If adding long-running operations, consider running in executor to avoid blocking.

### Security Best Practices

- Never log passwords or private key contents
- Use paramiko's AutoAddPolicy for host key acceptance (trade-off for ease of use)
- Private keys should be stored securely (GCP Secret Manager for production)
- Connection timeouts prevent hanging on unreachable hosts
- Non-root user in Docker container for security

### Testing Guidelines

- Mock Paramiko SSHClient for unit tests
- Test both success and error cases
- Verify proper connection cleanup (client.close() called)
- Test authentication fallback behavior
- Use pytest-asyncio for async test functions

## Tool Categories

### Command Execution
- `ssh_execute()`: Execute arbitrary shell commands
- `ssh_install_package()`: Install packages via apt/yum/pip/npm
- `ssh_run_script()`: Run bash/python/sh scripts

### File Transfer
- `ssh_upload_file()`: Upload file via SFTP
- `ssh_download_file()`: Download file via SFTP
- `ssh_create_directory()`: Create remote directory (with recursive option)

### System Information
- `ssh_get_system_info()`: Comprehensive system info (OS, kernel, CPU, memory, disk)
- `ssh_check_disk_space()`: Disk usage for specific path
- `ssh_list_processes()`: Top 20 processes by memory

## Docker and Cloud Run

The Dockerfile:
- Uses Python 3.12-slim for smaller image size
- Installs openssh-client for SSH functionality
- Creates non-root user (appuser) for security
- Creates .ssh directory with proper permissions (700)
- Exposes port 8080 (Cloud Run standard)
- Includes health check endpoint
- Environment variables can be set via --set-env-vars in gcloud deploy

Cloud Run deployment is fully automated via `gcloud run deploy --source .` which:
1. Detects Dockerfile and builds container image
2. Pushes to Google Container Registry
3. Creates/updates Cloud Run service
4. Configures traffic routing

## Integration with GCP Cloud Orchestrator

This SSH Executor is designed to work alongside the GCP Cloud Orchestrator MCP server:

**Typical Workflow:**
1. Use `gcp-cloud-orchestrator` to create a VM instance
2. Use `ssh-executor` to install packages and configure the VM
3. Use `ssh-executor` to deploy applications and run commands
4. Use `gcp-cloud-orchestrator` to manage VM lifecycle (stop/start/delete)

Both servers can be configured in Claude Desktop/Code simultaneously for seamless cloud resource management and configuration.

## Production Considerations

- **SSH Keys**: Store private keys in GCP Secret Manager and mount as environment variables
- **Network Access**: Ensure Cloud Run can reach target servers (firewall rules, VPC connector if needed)
- **Timeouts**: Adjust `SSH_TIMEOUT` and `COMMAND_TIMEOUT` for long-running operations
- **Logging**: Set `LOG_LEVEL=DEBUG` for troubleshooting, `INFO` for production
- **Authentication**: Cloud Run provides automatic service account credentials if needed for GCP integration
