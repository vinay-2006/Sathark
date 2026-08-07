import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from modules.incidents.priority_history import (
    save_history,
    get_history_by_incident,
    PriorityHistoryCreate,
)


@pytest.mark.asyncio
async def test_priority_history_persistence(db_session: AsyncSession):
    inc_id = str(uuid.uuid4())

    entry1 = PriorityHistoryCreate(
        incident_id=inc_id,
        old_score=None,
        new_score=25.0,
        old_priority=None,
        new_priority="LOW",
        factor_breakdown=[{"factor_name": "severity", "raw_score": 25.0}],
        evidence_snapshot={"severity_evidence": "LOW"},
        trigger="incident_created",
    )
    await save_history(db_session, entry1)

    entry2 = PriorityHistoryCreate(
        incident_id=inc_id,
        old_score=25.0,
        new_score=75.0,
        old_priority="LOW",
        new_priority="HIGH",
        factor_breakdown=[{"factor_name": "severity", "raw_score": 75.0}],
        evidence_snapshot={"severity_evidence": "HIGH"},
        trigger="complaint_merged",
    )
    await save_history(db_session, entry2)

    history = await get_history_by_incident(db_session, inc_id)

    assert len(history) == 2
    assert history[0].old_score is None
    assert history[0].new_score == 25.0
    assert history[0].trigger == "incident_created"

    assert history[1].old_score == 25.0
    assert history[1].new_score == 75.0
    assert history[1].old_priority == "LOW"
    assert history[1].new_priority == "HIGH"
    assert history[1].trigger == "complaint_merged"
