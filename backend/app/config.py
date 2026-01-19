"""Environment configuration for Agent Factory."""

import os
from functools import lru_cache
try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Azure OpenAI Configuration
    azure_openai_api_key: str = ""
    azure_openai_endpoint: str = ""
    azure_openai_version: str = "2024-12-01-preview"
    azure_gpt4o_model: str = "gpt-4"
    azure_gpt41_model: str = "gpt-4.1"
    azure_o3_model: str = "o3"
    azure_o4_mini_model: str = "o4-mini"
    azure_openai_embeddings_model: str = "text-embedding-3-large"

    # Anthropic Configuration
    anthropic_api_key: Optional[str] = None

    # LangSmith Configuration
    langchain_tracing_v2: bool = True
    langchain_api_key: Optional[str] = None
    langchain_project: str = "agentfactory"

    # Database Configuration
    database_url: str = "sqlite+aiosqlite:///./data/agent_factory.db"

    # Application Configuration
    debug: bool = False
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # Cost Tracking
    cost_alert_threshold: float = 10.0

    # Context Management
    context_offload_threshold: float = 0.6
    memory_root_path: str = "./data/memories"

    # Checkpoint Configuration
    checkpoint_db_path: str = "./data/checkpoints.db"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"  # Ignore extra fields from .env


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Set LangSmith environment variables
settings = get_settings()
if settings.langchain_tracing_v2:
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
if settings.langchain_api_key:
    os.environ["LANGCHAIN_API_KEY"] = settings.langchain_api_key
if settings.langchain_project:
    os.environ["LANGCHAIN_PROJECT"] = settings.langchain_project
