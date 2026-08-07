# =============================================================================
# schemas.complaint — Complaint domain schemas
# =============================================================================
# Pydantic models that define the shape of complaint data flowing through the
# API layer.  These are *transport* objects — they are NOT ORM models.
#
# TODO: Extend with fields required by each pipeline agent as they are
#       implemented (e.g. transcription text, NLP entities, duplicate score,
#       triage metadata).
# =============================================================================

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------
class ComplaintStatus(str, Enum):
    """Lifecycle states a complaint can pass through."""

    RECEIVED = "received"
    PROCESSING = "processing"
    ANALYSED = "analysed"
    DUPLICATE = "duplicate"
    TRIAGED = "triaged"
    RESOLVED = "resolved"
    REJECTED = "rejected"


class InputModality(str, Enum):
    """How the complaint was originally submitted."""

    TEXT = "text"
    VOICE = "voice"
    IMAGE = "image"


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------
class ComplaintCreate(BaseModel):
    """Payload for submitting a new complaint."""

    # TODO: Add file upload support for voice/image modalities.

    text: Optional[str] = Field(
        None,
        max_length=5000,
        description="Raw complaint text (required when modality is TEXT).",
    )
    modality: InputModality = Field(
        InputModality.TEXT,
        description="Input channel used to submit the complaint.",
    )
    language: Optional[str] = Field(
        None,
        max_length=10,
        description="ISO 639-1 language code (e.g. 'en', 'hi', 'ta').",
    )
    metadata: dict = Field(
        default_factory=dict,
        description="Arbitrary key-value metadata attached by the client.",
    )


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------
class ComplaintResponse(BaseModel):
    """Standard response after a complaint is created or queried."""

    id: UUID = Field(default_factory=uuid4)
    status: ComplaintStatus = ComplaintStatus.RECEIVED
    text: Optional[str] = None
    modality: InputModality = InputModality.TEXT
    language: Optional[str] = None
    metadata: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = None

    # TODO: Add agent-specific result fields:
    #   - transcription: Optional[str]        # Speech Agent output
    #   - nlp_entities: Optional[dict]         # NLP Agent output
    #   - duplicate_score: Optional[float]     # Duplicate Agent output
    #   - duplicate_of: Optional[UUID]         # Duplicate Agent output
    #   - triage_result: Optional[dict]        # Triage Agent output

    model_config = {"from_attributes": True}
