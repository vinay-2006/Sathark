import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, JSON, ForeignKey
from sqlalchemy.dialects.sqlite import BLOB
from core.database import Base


class IncidentTimeline(Base):
    """
    Append-only timeline events table for Incidents.
    No UPDATE or DELETE operations are exposed.
    """
    __tablename__ = "incident_timeline"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    incident_id = Column(String(36), nullable=False, index=True)
    event_type = Column(String(50), nullable=False)
    title = Column(String(255), nullable=False)
    detail = Column(JSON, nullable=True)
    actor = Column(String(100), nullable=True, default="SYSTEM")
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
