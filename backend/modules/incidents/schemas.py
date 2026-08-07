from datetime import datetime
from typing import Optional, Any
from uuid import UUID
from pydantic import BaseModel, Field
from modules.timeline.schemas import TimelineEventResponse
from modules.incidents.priority_history import PriorityHistoryResponse


class IncidentCreate(BaseModel):
    title: str
    description: Optional[str] = None
    category: Optional[str] = None
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    address: Optional[str] = None
    ward: Optional[str] = None
    initial_complaint_id: str
    evidence_data: Optional[dict[str, Any]] = None


class IncidentMergeRequest(BaseModel):
    incident_id: UUID
    complaint_id: str
    evidence_data: Optional[dict[str, Any]] = None


class IncidentResponse(BaseModel):
    id: UUID
    title: str
    description: Optional[str] = None
    category: Optional[str] = None
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    address: Optional[str] = None
    ward: Optional[str] = None
    status: str
    priority_level: Optional[str] = None
    priority_score: Optional[float] = None
    complaint_count: int
    complaint_ids: list[str]
    evidence_data: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    age_hours: float = 0.0

    model_config = {"from_attributes": True}


class IncidentDetail(IncidentResponse):
    timeline: list[TimelineEventResponse] = []
    priority_history: list[PriorityHistoryResponse] = []
