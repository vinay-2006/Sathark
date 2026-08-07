# =============================================================================
# models.incident — Incident ORM model
# =============================================================================
# An Incident groups one or more complaints about the same real-world problem.
# Each incident has a location (PostGIS geography), category, status, and a
# reference embedding for duplicate detection via pgvector cosine distance.
#
# PostgreSQL prerequisites:
#   CREATE EXTENSION IF NOT EXISTS vector;
#   CREATE EXTENSION IF NOT EXISTS postgis;
# =============================================================================

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    DateTime,
    Float,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base

try:
    from pgvector.sqlalchemy import Vector  # type: ignore[import]
    _PGVECTOR_AVAILABLE = True
except ImportError:
    Vector = None  # type: ignore[assignment]
    _PGVECTOR_AVAILABLE = False

_EMBEDDING_DIMENSION = 3072


class Incident(Base):
    """
    An Incident represents a unique real-world civic problem.

    Multiple complaints can be attached to a single incident if they are
    determined to be duplicates (same category, nearby location, high
    vector similarity).

    Columns:
        id              — UUID primary key (human-readable INC-xxx alias via code)
        incident_code   — Sequential human-readable code ("INC-102")
        category        — Complaint category ("Road", "Garbage", "Water", etc.)
        description     — Representative description (from the first complaint)
        status          — Incident lifecycle ("open", "in_progress", "resolved")
        latitude        — WGS-84 latitude
        longitude       — WGS-84 longitude
        complaint_count — Number of complaints attached to this incident
        embedding       — Reference embedding vector (3072-dim, pgvector)
        created_at      — UTC creation timestamp
        updated_at      — UTC last-update timestamp
    """

    __tablename__ = "incidents"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    incident_code: Mapped[str] = mapped_column(
        String(32),
        unique=True,
        nullable=False,
        index=True,
        comment="Human-readable incident identifier, e.g. INC-102.",
    )
    category: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True,
        comment="Complaint category: Road, Garbage, Water, Electricity, etc.",
    )
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Representative description from the first complaint.",
    )
    status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="open",
        index=True,
        comment="open | in_progress | resolved",
    )
    latitude: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="WGS-84 latitude of the incident location.",
    )
    longitude: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="WGS-84 longitude of the incident location.",
    )
    complaint_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        comment="Number of complaints attached to this incident.",
    )

    # Embedding vector — pgvector if available, JSON Text fallback
    if _PGVECTOR_AVAILABLE and Vector is not None:
        embedding: Mapped[list[float]] = mapped_column(
            Vector(_EMBEDDING_DIMENSION),
            nullable=False,
            comment="Reference embedding (3072-dim gemini-embedding-001).",
        )
    else:
        embedding: Mapped[str] = mapped_column(  # type: ignore[assignment]
            Text,
            nullable=False,
            comment="JSON-encoded embedding (pgvector not installed).",
        )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        onupdate=func.now(),
        nullable=True,
    )

    def __repr__(self) -> str:
        return (
            f"<Incident code={self.incident_code} category={self.category} "
            f"status={self.status} complaints={self.complaint_count}>"
        )
