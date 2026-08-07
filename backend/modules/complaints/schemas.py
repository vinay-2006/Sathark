import uuid
from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, ConfigDict, Field
from modules.complaints.constants import ComplaintStatus


class ComplaintCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    category: Optional[str] = None
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    address: Optional[str] = None
    ward: Optional[str] = None
    images: Optional[list[str]] = Field(default_factory=list)
    raw_evidence: Optional[dict[str, Any]] = Field(default_factory=dict)

    model_config = ConfigDict(from_attributes=True)


class ComplaintUpdateStatus(BaseModel):
    status: ComplaintStatus

    model_config = ConfigDict(from_attributes=True)


class ComplaintResponse(BaseModel):
    id: uuid.UUID
    reference_number: str
    title: str
    description: Optional[str] = None
    category: Optional[str] = None
    status: str
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    address: Optional[str] = None
    ward: Optional[str] = None
    incident_id: Optional[uuid.UUID] = None
    images: list[str] = Field(default_factory=list)
    raw_evidence: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
