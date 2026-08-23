"""Pydantic schemas for the Sathark Summarization Agent."""

from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


TriggerEvent = Literal[
    "complaint.merged",
    "incident.updated",
    "incident.status_changed",
    "evidence.added",
]

IncidentStatus = Literal[
    "open",
    "triaged",
    "in_progress",
    "escalated",
    "resolved",
    "closed",
]

Priority = Literal["critical", "high", "medium", "low"]


class ComplaintSummary(BaseModel):
    """Individual complaint details within an incident."""

    complaint_id: str = Field(..., description="Unique complaint identifier")
    description: str = Field(..., description="Text description of the complaint")
    submitted_at: str = Field(..., description="Submission timestamp (ISO 8601)")
    location: Optional[str] = Field(None, description="Optional complaint location")


class TriageSummary(BaseModel):
    """Triage analysis summary for a complaint."""

    complaint_id: str = Field(..., description="Target complaint identifier")
    severity: str = Field(..., description="Assessed severity level")
    key_issues: List[str] = Field(default_factory=list, description="Extracted key issues")
    affected_population: Optional[str] = Field(
        None, description="Estimated affected population description"
    )


class CVResult(BaseModel):
    """Computer vision analysis result associated with a complaint."""

    complaint_id: str = Field(..., description="Target complaint identifier")
    detection_type: str = Field(..., description="Detected issue type (e.g. pothole)")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Detection confidence score")
    description: str = Field(..., description="Visual evidence detail")
    image_id: Optional[str] = Field(None, description="Associated image identifier")


class TimelineEntry(BaseModel):
    """Incident audit timeline entry."""

    timestamp: str = Field(..., description="Event timestamp (ISO 8601)")
    event_type: str = Field(..., description="Lifecycle event type")
    description: str = Field(..., description="Description of event")


class SummarizationInput(BaseModel):
    """Input payload for the Summarization Agent."""

    incident_id: str = Field(..., min_length=1, description="Incident ID (e.g. INC-2026-00482)")
    trigger: TriggerEvent = Field(..., description="Lifecycle event trigger")
    category: str = Field(..., min_length=1, description="Incident category")
    current_status: IncidentStatus = Field(..., description="Current incident status")
    priority: Priority = Field(..., description="Assigned priority level")
    priority_explanation: str = Field(
        default="", description="Rationale behind priority assignment"
    )
    complaint_count: int = Field(..., ge=1, description="Total complaint count merged into incident")
    complaints: List[ComplaintSummary] = Field(
        ..., min_length=1, description="List of merged complaints"
    )
    triage_summaries: List[TriageSummary] = Field(
        default_factory=list, description="Triage analysis summaries"
    )
    cv_results: List[CVResult] = Field(
        default_factory=list, description="Computer vision detection results"
    )
    timeline: List[TimelineEntry] = Field(
        ..., min_length=1, description="Incident timeline audit log"
    )
    created_at: str = Field(..., description="Incident creation timestamp (ISO 8601)")
    last_updated_at: str = Field(..., description="Last update timestamp (ISO 8601)")

    @field_validator("complaint_count")
    @classmethod
    def validate_complaint_count_matches(cls, v: int, info) -> int:
        complaints = info.data.get("complaints")
        if complaints and v < len(complaints):
            raise ValueError(
                f"complaint_count ({v}) cannot be less than length of complaints list ({len(complaints)})"
            )
        return v


class SummarizationOutput(BaseModel):
    """Output summary payload produced by the Summarization Agent."""

    summary: str = Field(..., description="Generated concise incident summary (<= 120 words)")
    generated_at: str = Field(..., description="Generation timestamp (ISO 8601)")
    incident_id: str = Field(..., description="Incident ID matching input")
    trigger: TriggerEvent = Field(..., description="Trigger event matching input")
