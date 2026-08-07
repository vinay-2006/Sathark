import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Integer, DateTime, JSON, Text
from core.database import Base
from core.constants import IncidentStatus, PriorityLevel


class Incident(Base):
    """
    SQLAlchemy ORM model for Incident table.
    Note: complaint_ids and evidence_data are stored as JSON columns as temporary scaffolding
    until the complaints module is fully implemented.
    """
    __tablename__ = "incidents"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(50), nullable=True)
    location_lat = Column(Float, nullable=True)
    location_lng = Column(Float, nullable=True)
    address = Column(String(255), nullable=True)
    ward = Column(String(100), nullable=True)

    status = Column(String(50), nullable=False, default=IncidentStatus.OPEN.value)
    priority_level = Column(String(50), nullable=True)
    priority_score = Column(Float, nullable=True)
    complaint_count = Column(Integer, nullable=False, default=1)

    # Scaffolding JSON columns until complaints table FK exists
    # TODO: Replace with proper FK / join table when complaints module is implemented.
    complaint_ids = Column(JSON, nullable=False, default=list)
    evidence_data = Column(JSON, nullable=False, default=dict)

    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
