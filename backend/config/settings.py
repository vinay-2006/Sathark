# =============================================================================
# SATHARK AI Pipeline — Application Settings
# =============================================================================
# Centralised, validated configuration loaded from environment variables.
# Uses pydantic-settings for type-safe .env parsing with sensible defaults.
# =============================================================================

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent  # …/backend


# ---------------------------------------------------------------------------
# Settings Model
# ---------------------------------------------------------------------------
class Settings(BaseSettings):
    """
    Immutable, validated application settings.

    Values are loaded in priority order:
      1. Explicit environment variables
      2. .env file
      3. Defaults defined here
    """

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # -- Application --------------------------------------------------------
    app_name: str = "SATHARK AI Pipeline"
    app_env: Literal["development", "staging", "production"] = "development"
    app_debug: bool = True
    app_version: str = "0.1.0"

    # -- Server -------------------------------------------------------------
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1
    reload: bool = True

    # -- Database -----------------------------------------------------------
    database_url: str = "postgresql+asyncpg://postgres:password@localhost:5432/sathark"
    database_echo: bool = False

    # -- Redis --------------------------------------------------------------
    redis_url: str = "redis://localhost:6379/0"

    # -- Logging ------------------------------------------------------------
    log_level: str = "DEBUG"
    log_format: Literal["json", "text"] = "json"

    # -- Security -----------------------------------------------------------
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 30
    algorithm: str = "HS256"

    # -- AI / ML Cloud API Keys ----------------------------------------------
    groq_api_key: str = ""
    groq_timeout: float = 30.0
    groq_max_retries: int = 2
    gemini_api_key: str = ""

    # -- Embedding Model (BGE-M3) --------------------------------------------
    embedding_model_name: str = "BAAI/bge-m3"
    embedding_model_cache_dir: str = ""     # optional local path; empty = HuggingFace default
    embedding_batch_size: int = 1           # complaints are embedded one at a time

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


# ---------------------------------------------------------------------------
# Singleton accessor — use throughout the codebase
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached application settings instance."""
    return Settings()
