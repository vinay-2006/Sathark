import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from modules.timeline.constants import TimelineEventType
from modules.timeline.schemas import TimelineEventCreate
from modules.timeline.service import record_event, get_incident_timeline


@pytest.mark.asyncio
async def test_timeline_append_only_and_chronological(db_session: AsyncSession):
    inc_id = uuid.uuid4()

    # Append events
    e1 = await record_event(
        db_session,
        TimelineEventCreate(
            incident_id=inc_id,
            event_type=TimelineEventType.INCIDENT_CREATED,
            title="Incident Created",
            detail={"init": True},
        ),
    )
    e2 = await record_event(
        db_session,
        TimelineEventCreate(
            incident_id=inc_id,
            event_type=TimelineEventType.COMPLAINT_MERGED,
            title="Complaint Merged",
            detail={"complaint_id": "C-1"},
        ),
    )
    e3 = await record_event(
        db_session,
        TimelineEventCreate(
            incident_id=inc_id,
            event_type=TimelineEventType.PRIORITY_CHANGED,
            title="Priority Changed",
            detail={"old": 25, "new": 75},
        ),
    )

    events = await get_incident_timeline(db_session, inc_id)

    assert len(events) == 3
    assert events[0].event_type == TimelineEventType.INCIDENT_CREATED
    assert events[1].event_type == TimelineEventType.COMPLAINT_MERGED
    assert events[2].event_type == TimelineEventType.PRIORITY_CHANGED
    assert events[0].title == "Incident Created"
    assert events[1].title == "Complaint Merged"
    assert events[2].title == "Priority Changed"
