from typing import Optional, Any
from uuid import UUID
from pydantic import BaseModel, Field


class TriageInput(BaseModel):
    complaint_id: UUID
    title: str
    description: Optional[str] = None
    category: Optional[str] = None
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    address: Optional[str] = None
    ward: Optional[str] = None
    target_incident_id: Optional[UUID] = None
    raw_evidence: Optional[dict[str, Any]] = Field(default_factory=dict)


class TriageOutput(BaseModel):
    action: str  # "CREATE" or "MERGE"
    target_incident_id: Optional[UUID] = None
    mapped_evidence_data: dict[str, Any] = Field(default_factory=dict)
