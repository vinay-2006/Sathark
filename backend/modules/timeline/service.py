from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from modules.timeline import repository
from modules.timeline.schemas import TimelineEventCreate, TimelineEventResponse


async def record_event(db: AsyncSession, event_data: TimelineEventCreate) -> TimelineEventResponse:
    db_event = await repository.append_event(db, event_data)
    return TimelineEventResponse.model_validate(db_event)


async def get_incident_timeline(db: AsyncSession, incident_id: UUID) -> list[TimelineEventResponse]:
    events = await repository.get_by_incident_id(db, incident_id)
    return [TimelineEventResponse.model_validate(e) for e in events]
