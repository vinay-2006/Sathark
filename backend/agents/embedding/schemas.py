# =============================================================================
# agents.embedding.schemas — Pydantic models for Embedding Service I/O
# =============================================================================
# gemini-embedding-001 output dimension: 3072
# =============================================================================

from __future__ import annotations

from pydantic import BaseModel, Field

# Gemini embedding-001 output dimension
GEMINI_EMBEDDING_DIMENSION = 3072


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
