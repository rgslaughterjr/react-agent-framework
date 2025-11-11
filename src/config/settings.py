"""Configuration management for the agent framework."""

import os
from dataclasses import dataclass, field
from typing import Optional
from pathlib import Path


@dataclass
class AgentConfig:
    """Configuration for the AI agent."""

    # API Configuration
    anthropic_api_key: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    serper_api_key: str = field(default_factory=lambda: os.getenv("SERPER_API_KEY", ""))

    # Model Configuration
    model: str = field(default_factory=lambda: os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5-20250929"))
    max_tokens: int = field(default_factory=lambda: int(os.getenv("MAX_TOKENS", "4096")))
    temperature: float = field(default_factory=lambda: float(os.getenv("TEMPERATURE", "0.7")))

    # Agent Configuration
    max_iterations: int = field(default_factory=lambda: int(os.getenv("MAX_ITERATIONS", "10")))
    verbose: bool = field(default_factory=lambda: os.getenv("VERBOSE", "false").lower() == "true")

    # Memory Configuration
    memory_dir: Path = field(default_factory=lambda: Path(os.getenv("MEMORY_DIR", "./conversations")))
    max_memory_messages: int = field(default_factory=lambda: int(os.getenv("MAX_MEMORY_MESSAGES", "50")))

    # Error Handling Configuration
    max_retries: int = field(default_factory=lambda: int(os.getenv("MAX_RETRIES", "3")))
    retry_base_delay: float = field(default_factory=lambda: float(os.getenv("RETRY_BASE_DELAY", "1.0")))
    retry_max_delay: float = field(default_factory=lambda: float(os.getenv("RETRY_MAX_DELAY", "60.0")))
    circuit_breaker_threshold: int = field(default_factory=lambda: int(os.getenv("CIRCUIT_BREAKER_THRESHOLD", "5")))
    circuit_breaker_timeout: float = field(default_factory=lambda: float(os.getenv("CIRCUIT_BREAKER_TIMEOUT", "60.0")))

    def __post_init__(self):
        """Validate configuration after initialization."""
        if not self.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY must be set in environment or .env file")

        # Create memory directory if it doesn't exist
        self.memory_dir.mkdir(parents=True, exist_ok=True)

    def validate(self) -> None:
        """Validate all configuration values."""
        if self.max_tokens < 1:
            raise ValueError("MAX_TOKENS must be positive")
        if not 0 <= self.temperature <= 1:
            raise ValueError("TEMPERATURE must be between 0 and 1")
        if self.max_iterations < 1:
            raise ValueError("MAX_ITERATIONS must be positive")
        if self.max_memory_messages < 1:
            raise ValueError("MAX_MEMORY_MESSAGES must be positive")
        if self.max_retries < 0:
            raise ValueError("MAX_RETRIES must be non-negative")


def load_config() -> AgentConfig:
    """
    Load configuration from environment variables.

    Looks for a .env file in the current directory and loads it.

    Returns:
        AgentConfig: Configured agent settings.

    Raises:
        ValueError: If required configuration is missing or invalid.
    """
    # Try to load .env file if it exists
    env_path = Path(".env")
    if env_path.exists():
        try:
            from dotenv import load_dotenv
            load_dotenv(env_path)
        except ImportError:
            pass  # python-dotenv not installed, continue with system env vars

    config = AgentConfig()
    config.validate()
    return config
