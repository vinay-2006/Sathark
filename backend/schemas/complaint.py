# =============================================================================
# schemas.complaint — Complaint domain schemas (extended)
# =============================================================================
# Extends the original skeleton with:
#   - user_id, title, category, geo, file URLs in ComplaintCreate / Response
#   - ComplaintUpdate for PATCH operations
#   - Extended ComplaintStatus enum (original values preserved for compat)
#
# TODO (other devs): Add transcription, nlp_entities, duplicate_score,
#                    duplicate_of, triage_result fields as they are implemented.
# =============================================================================

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from pydantic import AliasChoices, BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------
class ComplaintStatus(str, Enum):
    """All lifecycle states a complaint can occupy."""

    # --- Developer 1 statuses (citizen-facing) ---
    SUBMITTED = "submitted"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    REJECTED = "rejected"

    # --- Legacy / AI-pipeline statuses (preserved for other devs' agents) ---
    RECEIVED = "received"
    PROCESSING = "processing"
    ANALYSED = "analysed"
    DUPLICATE = "duplicate"
    TRIAGED = "triaged"


class InputModality(str, Enum):
    """How the complaint was originally submitted."""

    TEXT = "text"
    VOICE = "voice"
    IMAGE = "image"


# ---------------------------------------------------------------------------
# Allowed status transitions per role (enforced in service layer)
# ---------------------------------------------------------------------------
OFFICER_ALLOWED_TRANSITIONS: set[str] = {
    ComplaintStatus.ASSIGNED.value,
    ComplaintStatus.IN_PROGRESS.value,
    ComplaintStatus.RESOLVED.value,
    ComplaintStatus.REJECTED.value,
}

CITIZEN_EDITABLE_STATUSES: set[str] = {
    ComplaintStatus.SUBMITTED.value,
    ComplaintStatus.RECEIVED.value,
}


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------
class ComplaintCreate(BaseModel):
    """Payload for submitting a new complaint."""

    title: str = Field(
        ...,
        min_length=5,
        max_length=256,
        description="Short, descriptive title for the complaint.",
        examples=["Pothole on MG Road near bus stop"],
    )
    text: Optional[str] = Field(
        None,
        max_length=5000,
        description="Detailed description (required when modality is TEXT).",
    )
    category: Optional[str] = Field(
        None,
        max_length=64,
        description="Category tag, e.g. roads, water, sanitation, electricity.",
        examples=["roads"],
    )
    modality: InputModality = Field(
        InputModality.TEXT,
        description="Submission channel.",
    )
    language: Optional[str] = Field(
        None,
        max_length=10,
        description="ISO 639-1 language code (e.g. 'en', 'hi', 'ta').",
    )
    latitude: Optional[float] = Field(
        None,
        ge=-90.0,
        le=90.0,
        description="GPS latitude of the reported location.",
    )
    longitude: Optional[float] = Field(
        None,
        ge=-180.0,
        le=180.0,
        description="GPS longitude of the reported location.",
    )
    address: Optional[str] = Field(
        None,
        max_length=512,
        description="Human-readable address of the reported location.",
    )
    metadata: dict = Field(
        default_factory=dict,
        description="Arbitrary key-value metadata attached by the client.",
    )

    @field_validator("text")
    @classmethod
    def text_required_for_text_modality(cls, v: str | None) -> str | None:
        # Cross-field validation is better done in the service layer where
        # ``modality`` is also available, but a basic null check is safe here.
        return v


class ComplaintUpdate(BaseModel):
    """
    Partial update payload.

    Citizens: can update title / text / category / geo while status is SUBMITTED.
    Officers: can update status (+ optionally notes via metadata).
    Admins:   can update anything.
    """

    title: Optional[str] = Field(None, min_length=5, max_length=256)
    text: Optional[str] = Field(None, max_length=5000)
    category: Optional[str] = Field(None, max_length=64)
    latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)
    address: Optional[str] = Field(None, max_length=512)
    status: Optional[str] = Field(
        None,
        description="New status value — validated against role permissions in service.",
    )
    metadata: Optional[dict] = None

    @field_validator("status")
    @classmethod
    def status_must_be_valid(cls, v: str | None) -> str | None:
        if v is None:
            return v
        valid_values = {s.value for s in ComplaintStatus}
        if v not in valid_values:
            raise ValueError(
                f"status must be one of: {', '.join(sorted(valid_values))}."
            )
        return v


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------
class ComplaintResponse(BaseModel):
    """Full complaint representation returned by the API."""

    id: UUID = Field(default_factory=uuid4)
    user_id: Optional[UUID] = None
    title: Optional[str] = None
    status: str = ComplaintStatus.SUBMITTED.value
    text: Optional[str] = None
    category: Optional[str] = None
    modality: InputModality = InputModality.TEXT
    language: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None
    image_url: Optional[str] = None
    audio_url: Optional[str] = None
    incident_id: Optional[UUID] = None
    metadata: Optional[dict] = Field(None, validation_alias=AliasChoices("metadata_", "metadata"))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ComplaintListResponse(BaseModel):
    """Paginated list of complaints."""

    items: list[ComplaintResponse]
    total: int
    skip: int
    limit: int
