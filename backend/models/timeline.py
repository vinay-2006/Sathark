# =============================================================================
# models.timeline — Timeline / audit-trail ORM model
# =============================================================================
# Every meaningful action on a complaint is recorded as a TimelineEvent.
# This gives citizens, officers, and admins a complete, immutable audit trail.
#
# Relationships:
#   TimelineEvent (N) ──── (1) Complaint
# =============================================================================

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, UUIDPrimaryKeyMixin


class TimelineEvent(UUIDPrimaryKeyMixin, Base):
    """
    An immutable audit event attached to a complaint.

    Once written, timeline rows should never be updated or deleted —
    they form the complaint's provenance chain.
    """

    __tablename__ = "timeline_events"

    # -- Ownership -----------------------------------------------------------
    complaint_id: Mapped[str] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("complaints.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # -- Event details -------------------------------------------------------
    event: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Human-readable description, e.g. 'Status changed to in_progress'.",
    )
    performed_by: Mapped[str | None] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=True,
        comment="UUID of the user who triggered the event; NULL for system events.",
    )
    event_type: Mapped[str] = mapped_column(
        String(64),
        default="system",
        nullable=False,
        comment="system | status_change | file_upload | assignment | resolution",
    )
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    # -- Relationships -------------------------------------------------------
    complaint: Mapped["Complaint"] = relationship(  # type: ignore[name-defined]
        "Complaint",
        back_populates="timeline_events",
        lazy="select",
    )

    # -- Indexes -------------------------------------------------------------
    __table_args__ = (
        Index("ix_timeline_complaint_ts", "complaint_id", "timestamp"),
    )

    def __repr__(self) -> str:
        return f"<TimelineEvent id={self.id} complaint_id={self.complaint_id}>"
