# =============================================================================
# config.embedding — Centralized Embedding Subsystem Configuration
# =============================================================================
# All embedding constants live here. Override any value via environment
# variables — no code change required.
#
# Usage:
#   from config.embedding import cfg as emb_cfg
#   threshold = emb_cfg.SIMILARITY_THRESHOLD
# =============================================================================

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _env_float(key: str, default: float) -> float:
    return float(os.getenv(key, str(default)))


def _env_int(key: str, default: int) -> int:
    return int(os.getenv(key, str(default)))


def _env_str(key: str, default: str) -> str:
    return os.getenv(key, default)


def _env_frozenset(key: str, default: str) -> frozenset[str]:
    raw = os.getenv(key, default)
    return frozenset(item.strip() for item in raw.split(",") if item.strip())


@dataclass(frozen=True)
class EmbeddingConfig:
    """
    Immutable configuration snapshot for the Embedding subsystem.

    All values are read from environment variables at import time and
    cached — changes to env vars after import are NOT reflected.

    Environment variable → field mapping is documented on each field.
    """

    # -----------------------------------------------------------------------
    # Model
    # -----------------------------------------------------------------------
    EMBEDDING_MODEL: str = field(
        default_factory=lambda: _env_str("EMBEDDING_MODEL", "gemini-embedding-001")
    )
    """Gemini model name.  Env: EMBEDDING_MODEL"""

    EMBEDDING_DIMENSION: int = field(
        default_factory=lambda: _env_int("EMBEDDING_DIMENSION", 3072)
    )
    """Expected output vector length.  Env: EMBEDDING_DIMENSION"""

    EMBEDDING_TASK_TYPE: str = field(
        default_factory=lambda: _env_str("EMBEDDING_TASK_TYPE", "RETRIEVAL_DOCUMENT")
    )
    """Gemini task type passed to embed_content.  Env: EMBEDDING_TASK_TYPE"""

    # -----------------------------------------------------------------------
    # Duplicate detection
    # -----------------------------------------------------------------------
    SIMILARITY_THRESHOLD: float = field(
        default_factory=lambda: _env_float("SIMILARITY_THRESHOLD", 0.85)
    )
    """
    Cosine similarity threshold above which two complaints are considered
    duplicates.  Calibrated against gemini-embedding-001.
    Env: SIMILARITY_THRESHOLD
    """

    LOCATION_RADIUS_METERS: float = field(
        default_factory=lambda: _env_float("LOCATION_RADIUS_METERS", 50.0)
    )
    """
    Maximum distance (metres) between two complaints before the location
    filter rejects a semantic duplicate hit.
    Env: LOCATION_RADIUS_METERS
    """

    # -----------------------------------------------------------------------
    # Retry / backoff
    # -----------------------------------------------------------------------
    MAX_RETRIES: int = field(
        default_factory=lambda: _env_int("EMBEDDING_MAX_RETRIES", 3)
    )
    """Number of retry attempts after first failure.  Env: EMBEDDING_MAX_RETRIES"""

    INITIAL_BACKOFF: float = field(
        default_factory=lambda: _env_float("EMBEDDING_INITIAL_BACKOFF", 1.0)
    )
    """Base delay in seconds for first retry.  Env: EMBEDDING_INITIAL_BACKOFF"""

    MAX_BACKOFF: float = field(
        default_factory=lambda: _env_float("EMBEDDING_MAX_BACKOFF", 16.0)
    )
    """Maximum delay cap in seconds.  Env: EMBEDDING_MAX_BACKOFF"""

    JITTER_FACTOR: float = field(
        default_factory=lambda: _env_float("EMBEDDING_JITTER_FACTOR", 0.20)
    )
    """
    Fraction of computed delay added/subtracted as random jitter.
    0.20 means ±20%.  Env: EMBEDDING_JITTER_FACTOR
    """

    RETRYABLE_HTTP_CODES: frozenset[str] = field(
        default_factory=lambda: _env_frozenset(
            "EMBEDDING_RETRYABLE_CODES", "429,503"
        )
    )
    """HTTP status code strings that trigger a retry.  Env: EMBEDDING_RETRYABLE_CODES"""

    RETRYABLE_ERROR_TERMS: tuple[str, ...] = field(
        default_factory=lambda: tuple(
            _env_frozenset(
                "EMBEDDING_RETRYABLE_TERMS",
                "rate,quota,overload,resource_exhausted,RESOURCE_EXHAUSTED",
            )
        )
    )
    """Substring tokens in error messages that trigger a retry."""

    NON_RETRYABLE_HTTP_CODES: frozenset[str] = field(
        default_factory=lambda: _env_frozenset(
            "EMBEDDING_NON_RETRYABLE_CODES", "400,401,403,404"
        )
    )
    """HTTP codes that must NOT be retried.  Env: EMBEDDING_NON_RETRYABLE_CODES"""

    # -----------------------------------------------------------------------
    # Cache
    # -----------------------------------------------------------------------
    CACHE_SIZE: int = field(
        default_factory=lambda: _env_int("EMBEDDING_CACHE_SIZE", 1024)
    )
    """Maximum number of embeddings held in the in-process LRU cache.  Env: EMBEDDING_CACHE_SIZE"""

    # -----------------------------------------------------------------------
    # Input validation
    # -----------------------------------------------------------------------
    MAX_TEXT_LENGTH: int = field(
        default_factory=lambda: _env_int("EMBEDDING_MAX_TEXT_LENGTH", 10_000)
    )
    """Maximum allowed input text length in characters.  Env: EMBEDDING_MAX_TEXT_LENGTH"""

    MIN_TEXT_LENGTH: int = field(
        default_factory=lambda: _env_int("EMBEDDING_MIN_TEXT_LENGTH", 1)
    )
    """Minimum allowed input text length after normalization.  Env: EMBEDDING_MIN_TEXT_LENGTH"""

    # -----------------------------------------------------------------------
    # API
    # -----------------------------------------------------------------------
    API_TIMEOUT: float = field(
        default_factory=lambda: _env_float("EMBEDDING_API_TIMEOUT", 30.0)
    )
    """Seconds before an individual Gemini API call is timed out.  Env: EMBEDDING_API_TIMEOUT"""

    # -----------------------------------------------------------------------
    # Batch
    # -----------------------------------------------------------------------
    BATCH_CONCURRENCY: int = field(
        default_factory=lambda: _env_int("EMBEDDING_BATCH_CONCURRENCY", 5)
    )
    """
    Maximum number of concurrent Gemini API calls during embed_many().
    Controls API throughput without overwhelming the rate limit.
    Env: EMBEDDING_BATCH_CONCURRENCY
    """


# Module-level singleton — import and use directly
cfg = EmbeddingConfig()
