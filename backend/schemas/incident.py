# =============================================================================
# schemas.incident — Incident request/response schemas
# =============================================================================
# Source: Prioritization-Agent/Sathark/backend/modules/incidents/schemas.py
# Imports adapted: modules.timeline.* → core.constants, models.priority_history
# =============================================================================

from datetime import datetime
from typing import Optional, Any
from uuid import UUID
from pydantic import BaseModel, Field
from core.constants import TimelineEventType
from models.priority_history import PriorityHistoryResponse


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


class IncidentStatusUpdateRequest(BaseModel):
    status: str
    note: Optional[str] = None


class IncidentResponse(BaseModel):
    id: str
    incident_code: Optional[str] = None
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
    complaint_ids: list[str] = []
    evidence_data: dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime
    age_hours: float = 0.0

    model_config = {"from_attributes": True}


class IncidentTimelineEventResponse(BaseModel):
    id: str
    incident_id: str
    event_type: str
    title: str
    detail: Optional[dict[str, Any]] = None
    actor: Optional[str] = "SYSTEM"
    created_at: datetime

    model_config = {"from_attributes": True}


class IncidentDetail(IncidentResponse):
    timeline: list[IncidentTimelineEventResponse] = []
    priority_history: list[PriorityHistoryResponse] = []
