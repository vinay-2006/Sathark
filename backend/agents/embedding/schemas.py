# =============================================================================
# agents.embedding.schemas — Pydantic models for Embedding Agent I/O
# =============================================================================

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field


class EmbeddingInput(BaseModel):
    """Input to the EmbeddingService."""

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
    Result returned by EmbeddingService.embed().

    Matches the documented output contract:
    {
        "embedding_id": "...",
        "dimension": 1024,
        "embedding": [...]
    }
    """

    embedding_id: str = Field(
        ...,
        description="UUID of the persisted embedding record.",
    )
    dimension: int = Field(
        ...,
        description="Dimensionality of the embedding vector (1024 for BGE-M3).",
    )
    embedding: list[float] = Field(
        ...,
        description="The embedding vector itself.",
    )
