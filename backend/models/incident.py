# =============================================================================
# models.incident — Incident ORM model (Enriched)
# =============================================================================
# An Incident groups one or more complaints about the same real-world problem.
# Each incident has a location, category, status, priority, evidence data,
# and a reference embedding for duplicate detection via pgvector cosine distance.
#
# This model merges:
#   - Main's original fields (incident_code, embedding, pgvector)
#   - Priority-Agent's fields (evidence_data, complaint_ids, priority_score/level)
#
# PostgreSQL prerequisites:
#   CREATE EXTENSION IF NOT EXISTS vector;
# =============================================================================

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    Float,
    Integer,
    String,
    Text,
    JSON,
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
    """

    __tablename__ = "incidents"

    # --- Identity ---
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    incident_code: Mapped[str | None] = mapped_column(
        String(32),
        unique=True,
        nullable=True,
        index=True,
        comment="Human-readable incident identifier, e.g. INC-102.",
    )

    # --- Content ---
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        default="",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Representative description from the first complaint.",
    )
    category: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        index=True,
        comment="Complaint category: Road, Garbage, Water, Electricity, etc.",
    )

    # --- Location ---
    latitude: Mapped[float | None] = mapped_column(
        Float, nullable=True, comment="WGS-84 latitude."
    )
    longitude: Mapped[float | None] = mapped_column(
        Float, nullable=True, comment="WGS-84 longitude."
    )

    address: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    ward: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    # --- Status & Priority (from Priority-Agent) ---
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="OPEN",
        index=True,
        comment="OPEN | UNDER_REVIEW | IN_PROGRESS | RESOLVED | CLOSED",
    )
    priority_level: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )
    priority_score: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    # --- Complaint tracking (from Priority-Agent) ---
    complaint_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1,
        comment="Number of complaints attached to this incident.",
    )
    complaint_ids: Mapped[dict | None] = mapped_column(
        JSON, nullable=False, default=list,
        comment="JSON list of linked complaint IDs.",
    )

    # --- Evidence (from Priority-Agent) ---
    evidence_data: Mapped[dict | None] = mapped_column(
        JSON, nullable=False, default=dict,
        comment="Aggregated evidence from NLP/CV/Triage agents.",
    )

    # --- Embedding vector (from Main — pgvector) ---
    if _PGVECTOR_AVAILABLE and Vector is not None:
        embedding: Mapped[list[float] | None] = mapped_column(
            Vector(_EMBEDDING_DIMENSION),
            nullable=True,
            comment="Reference embedding (3072-dim gemini-embedding-001).",
        )
    else:
        embedding: Mapped[str | None] = mapped_column(  # type: ignore[assignment]
            Text,
            nullable=True,
            comment="JSON-encoded embedding (pgvector not installed).",
        )

    # --- Timestamps ---
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self) -> str:
        return (
            f"<Incident id={self.id} code={self.incident_code} "
            f"category={self.category} status={self.status} "
            f"priority={self.priority_level} complaints={self.complaint_count}>"
        )
