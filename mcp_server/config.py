"""
Configuration Management

Loads configuration from environment variables using Pydantic Settings.
"""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    All settings can be configured via environment variables or .env file.
    """

    # SSH Configuration
    ssh_default_user: str | None = Field(
        default=None,
        description="Default SSH username for connections",
        validation_alias="SSH_DEFAULT_USER"
    )

    ssh_default_key_path: str | None = Field(
        default=None,
        description="Default path to SSH private key",
        validation_alias="SSH_DEFAULT_KEY_PATH"
    )

    ssh_default_port: int = Field(
        default=22,
        description="Default SSH port",
        validation_alias="SSH_DEFAULT_PORT"
    )

    ssh_timeout: int = Field(
        default=30,
        description="SSH connection timeout in seconds",
        validation_alias="SSH_TIMEOUT"
    )

    command_timeout: int = Field(
        default=300,
        description="Command execution timeout in seconds",
        validation_alias="COMMAND_TIMEOUT"
    )

    # Application Configuration
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)",
        validation_alias="LOG_LEVEL"
    )

    # Model configuration for loading from .env file
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


# Global settings instance
settings = Settings()
