# =============================================================================
# models.embedding — Embedding ORM model (pgvector)
# =============================================================================
# Stores one embedding record per complaint.
# The ``vector`` column uses the pgvector extension via sqlalchemy-pgvector.
#
# Setup:
#   In PostgreSQL: CREATE EXTENSION IF NOT EXISTS vector;
#   In Alembic:    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
# =============================================================================

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base

try:
    from pgvector.sqlalchemy import Vector  # type: ignore[import]
    _PGVECTOR_AVAILABLE = True
except ImportError:
    # Graceful degradation: store as Text if pgvector is not installed.
    # This allows the service to run without pgvector during development.
    Vector = None  # type: ignore[assignment]
    _PGVECTOR_AVAILABLE = False


# BGE-M3 output dimension
_BGE_DIMENSION = 1024


def _vector_column():
    """Return the correct column type depending on pgvector availability."""
    if _PGVECTOR_AVAILABLE and Vector is not None:
        return mapped_column(Vector(_BGE_DIMENSION), nullable=False)
    # Fallback: store as Text (JSON array). Not queryable as a vector.
    return mapped_column(Text, nullable=False)


class Embedding(Base):
    """
    Persistent storage for a complaint embedding.

    One row per complaint.  The ``vector`` column stores the 1024-dimensional
    BGE-M3 embedding.  Duplicate detection will query this table using
    pgvector's cosine distance operator (<=>), but that is NOT implemented here.

    Columns:
        id            — UUID primary key
        complaint_id  — UUID of the linked complaint (nullable for standalone use)
        model_name    — Model that generated the embedding (e.g. "BAAI/bge-m3")
        dimension     — Vector dimensionality (1024)
        source_text   — The text that was embedded (for audit/debugging)
        vector        — The embedding vector (pgvector or Text fallback)
        created_at    — UTC timestamp of insertion
    """

    __tablename__ = "embeddings"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    complaint_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        nullable=True,
        index=True,
        comment="FK to complaints.id — nullable for standalone embedding use.",
    )
    model_name: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        default="BAAI/bge-m3",
    )
    dimension: Mapped[int] = mapped_column(
        nullable=False,
        default=_BGE_DIMENSION,
    )
    source_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="The text that was embedded — kept for audit and debugging.",
    )
    # Vector column — pgvector if available, Text fallback otherwise
    if _PGVECTOR_AVAILABLE and Vector is not None:
        vector: Mapped[list[float]] = mapped_column(
            Vector(_BGE_DIMENSION),
            nullable=False,
        )
    else:
        vector: Mapped[str] = mapped_column(  # type: ignore[assignment]
            Text,
            nullable=False,
            comment="JSON-encoded float array (pgvector not installed).",
        )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<Embedding id={self.id} complaint_id={self.complaint_id} "
            f"model={self.model_name} dim={self.dimension}>"
        )
