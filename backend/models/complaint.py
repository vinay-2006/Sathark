# =============================================================================
# models.complaint — Complaint ORM model (extended)
# =============================================================================
# Extended from the original skeleton to include:
#   - user_id foreign key (owner)
#   - title, category, geo fields, address
#   - image_url, audio_url (set by file upload endpoints)
#   - incident_id (set by Incident Engine — Developer 2)
#   - back-populates relationships to User and TimelineEvent
#
# All original fields (text, modality, language, status, metadata_) are
# preserved verbatim — other developers' agents continue to work unchanged.
#
# TODO (other devs):
#   - Add transcription (Text)
#   - Add nlp_entities  (JSONB)
#   - Add duplicate_score (Float)
#   - Add duplicate_of   (ForeignKey → self)
#   - Add triage_result  (JSONB)
# =============================================================================

from __future__ import annotations

from sqlalchemy import Float, ForeignKey, Index, JSON, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Complaint(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Persistent representation of a citizen complaint.

    Lifecycle:
        submitted → assigned → in_progress → resolved / rejected
        (legacy)  received → processing → analysed → triaged → resolved → rejected
    """

    __tablename__ = "complaints"

    # -- Ownership -----------------------------------------------------------
    user_id: Mapped[str | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="FK → users.id. NULL for anonymous / legacy complaints.",
    )

    # -- Core fields ---------------------------------------------------------
    title: Mapped[str | None] = mapped_column(
        String(256),
        nullable=True,
        comment="Short human-readable summary of the complaint.",
    )
    text: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        index=True,
        comment="E.g. roads, water, sanitation, electricity.",
    )
    modality: Mapped[str] = mapped_column(String(16), default="text")
    language: Mapped[str | None] = mapped_column(String(10), nullable=True)
    status: Mapped[str] = mapped_column(
        String(24),
        default="submitted",
        nullable=False,
        index=True,
        comment="submitted | assigned | in_progress | resolved | rejected (+ legacy values).",
    )

    # -- Location ------------------------------------------------------------
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)

    # -- Media ---------------------------------------------------------------
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    audio_url: Mapped[str | None] = mapped_column(Text, nullable=True)

    # -- Cross-module fields (set by other developers' agents) ---------------
    incident_id: Mapped[str | None] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=True,
        comment="Set by Incident Engine (Developer 2) after grouping.",
    )
    metadata_: Mapped[dict | None] = mapped_column(
        "metadata", JSON, nullable=True, default=dict
    )

    # -- Relationships -------------------------------------------------------
    user: Mapped["User | None"] = relationship(  # type: ignore[name-defined]
        "User",
        back_populates="complaints",
        lazy="select",
    )
    timeline_events: Mapped[list["TimelineEvent"]] = relationship(  # type: ignore[name-defined]
        "TimelineEvent",
        back_populates="complaint",
        lazy="select",
        cascade="all, delete-orphan",
    )

    # -- Indexes -------------------------------------------------------------
    __table_args__ = (
        Index("ix_complaints_status_created", "status", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Complaint id={self.id} status={self.status}>"
