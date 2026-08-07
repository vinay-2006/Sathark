import uuid
from typing import Optional, Any
from pydantic import BaseModel, Field
from modules.complaints.schemas import ComplaintResponse
from modules.incidents.schemas import IncidentResponse
from agents.triage.schemas import TriageOutput
from agents.priority.constants import PriorityEngineConfig


class PipelineInput(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    category: Optional[str] = None
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    address: Optional[str] = None
    ward: Optional[str] = None
    images: Optional[list[str]] = Field(default_factory=list)
    target_incident_id: Optional[uuid.UUID] = None
    raw_evidence: Optional[dict[str, Any]] = Field(default_factory=dict)
    priority_config: Optional[PriorityEngineConfig] = None


class PipelineOutput(BaseModel):
    complaint: ComplaintResponse
    triage: TriageOutput
    incident: IncidentResponse
