from typing import Sequence
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from modules.timeline.models import IncidentTimeline
from modules.timeline.schemas import TimelineEventCreate


async def append_event(db: AsyncSession, event_data: TimelineEventCreate) -> IncidentTimeline:
    """Append a new event to the incident timeline (INSERT only)."""
    db_event = IncidentTimeline(
        incident_id=str(event_data.incident_id),
        event_type=event_data.event_type.value if hasattr(event_data.event_type, "value") else str(event_data.event_type),
        title=event_data.title,
        detail=event_data.detail,
        actor=event_data.actor or "SYSTEM",
    )
    db.add(db_event)
    await db.commit()
    await db.refresh(db_event)
    return db_event


async def get_by_incident_id(db: AsyncSession, incident_id: UUID) -> Sequence[IncidentTimeline]:
    """Retrieve timeline events for an incident ordered by created_at ascending."""
    stmt = (
        select(IncidentTimeline)
        .where(IncidentTimeline.incident_id == str(incident_id))
        .order_by(IncidentTimeline.created_at.asc())
    )
    result = await db.execute(stmt)
    return result.scalars().all()
