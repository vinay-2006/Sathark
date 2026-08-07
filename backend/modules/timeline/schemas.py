from datetime import datetime
from typing import Optional, Any
from uuid import UUID
from pydantic import BaseModel, Field
from modules.timeline.constants import TimelineEventType


class TimelineEventCreate(BaseModel):
    incident_id: UUID
    event_type: TimelineEventType
    title: str
    detail: Optional[dict[str, Any]] = None
    actor: Optional[str] = "SYSTEM"


class TimelineEventResponse(BaseModel):
    id: UUID
    incident_id: UUID
    event_type: TimelineEventType
    title: str
    detail: Optional[dict[str, Any]] = None
    actor: Optional[str] = "SYSTEM"
    created_at: datetime

    model_config = {"from_attributes": True}
