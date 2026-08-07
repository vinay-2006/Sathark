# =============================================================================
# models.complaint — Complaint ORM model
# =============================================================================
# Represents a citizen complaint persisted in the database.
#
# TODO: Add columns for each agent's output as they are implemented:
#       - transcription (Text)
#       - nlp_entities  (JSONB)
#       - duplicate_score (Float)
#       - duplicate_of    (ForeignKey → self)
#       - triage_result   (JSONB)
# =============================================================================

from __future__ import annotations

from sqlalchemy import String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Complaint(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Persistent representation of a citizen complaint.

    Lifecycle:
        received → processing → analysed → triaged → resolved
    """

    __tablename__ = "complaints"

    text: Mapped[str | None] = mapped_column(Text, nullable=True)
    modality: Mapped[str] = mapped_column(String(16), default="text")
    language: Mapped[str | None] = mapped_column(String(10), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="received")
    metadata_: Mapped[dict | None] = mapped_column(
        "metadata", JSONB, nullable=True, default=dict
    )

    # TODO: Add relationship to a `DuplicateGroup` model once Duplicate
    #       Detection Agent is implemented.

    def __repr__(self) -> str:
        return f"<Complaint id={self.id} status={self.status}>"
