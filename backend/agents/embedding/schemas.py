# =============================================================================
# agents.embedding.schemas — Pydantic models for Embedding Service I/O
# =============================================================================
# API contracts (EmbeddingInput, EmbeddingResult) are unchanged.
# EmbeddingMetadata is additive — returned alongside EmbeddingResult.
#
# gemini-embedding-001 output dimension: 3072
# =============================================================================

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field

# Gemini embedding-001 output dimension — also exported from config.embedding
GEMINI_EMBEDDING_DIMENSION = 3072


# ---------------------------------------------------------------------------
# API Contract — unchanged
# ---------------------------------------------------------------------------

class EmbeddingInput(BaseModel):
    """Request body for EmbeddingService.embed()."""

    text: str = Field(
        ...,
        min_length=1,
        max_length=10_000,
        description="Complaint text to embed.",
    )
    complaint_id: str | None = Field(
        None,
        description="Optional complaint UUID for tracing and DB linkage.",
    )


class EmbeddingResult(BaseModel):
    """
    Output of EmbeddingService.embed().

    Matches the documented contract:
    {
        "embedding_id": "...",
        "dimension": 3072,
        "embedding": [...]
    }

    The optional ``metadata`` field is additive — existing callers that do
    not use it are unaffected.
    """

    embedding_id: str = Field(
        ...,
        description="UUID of the persisted embedding record.",
    )
    dimension: int = Field(
        ...,
        description="Dimensionality of the vector (3072 for gemini-embedding-001).",
    )
    embedding: list[float] = Field(
        ...,
        description="The embedding vector.",
    )
    metadata: "EmbeddingMetadata | None" = Field(
        None,
        description="Optional generation metadata. Present when available.",
    )


# ---------------------------------------------------------------------------
# Metadata (Task 7) — additive, not part of the core API contract
# ---------------------------------------------------------------------------

class EmbeddingMetadata(BaseModel):
    """
    Generation metadata returned alongside EmbeddingResult.

    Supports observability, caching analysis, and future dashboard integrations.

    Example:
    {
        "dimension":    3072,
        "latency_ms":   514,
        "cached":       false,
        "retry_count":  0,
        "model":        "gemini-embedding-001",
        "created_at":   "2026-08-07T12:00:00Z"
    }
    """

    dimension: int = Field(
        ...,
        description="Output vector dimensionality.",
    )
    latency_ms: float = Field(
        ...,
        description="Total embedding generation time in milliseconds "
                    "(0 if served from cache).",
    )
    cached: bool = Field(
        ...,
        description="True if the embedding was served from the in-process LRU cache.",
    )
    retry_count: int = Field(
        default=0,
        description="Number of API retries performed (0 on first-attempt success).",
    )
    model: str = Field(
        ...,
        description="Model identifier used to generate this embedding.",
    )
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(),
        description="ISO-8601 UTC timestamp of when the embedding was generated.",
    )

    @classmethod
    def build(
        cls,
        *,
        dimension: int,
        latency_ms: float,
        cached: bool,
        retry_count: int,
        model: str,
    ) -> "EmbeddingMetadata":
        """Convenience factory."""
        return cls(
            dimension=dimension,
            latency_ms=round(latency_ms, 2),
            cached=cached,
            retry_count=retry_count,
            model=model,
        )
