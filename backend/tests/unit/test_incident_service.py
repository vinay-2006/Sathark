import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from modules.incidents.schemas import IncidentCreate, IncidentMergeRequest
from modules.incidents.service import (
    create_incident,
    merge_complaint,
    get_incident,
    list_incidents,
)
from modules.incidents.exceptions import IncidentNotFoundError
from agents.priority.constants import PriorityEngineConfig


def get_test_config() -> PriorityEngineConfig:
    """Explicit test config: severity-only weighting for deterministic results."""
    return PriorityEngineConfig(
        factor_weights={
            "severity": 1.0,
            "public_impact": 0.0,
            "duplicate_growth": 0.0,
            "aging": 0.0,
            "critical_infrastructure": 0.0,
            "citizen_signals": 0.0,
            "visual_severity": 0.0,
        },
        severity_score_map={"CRITICAL": 100.0, "HIGH": 75.0, "MEDIUM": 50.0, "LOW": 25.0},
        public_impact_score_map={"HIGH": 100.0, "MEDIUM": 50.0, "LOW": 25.0},
        infrastructure_tier_scores={"HIGH": 100.0, "MEDIUM": 50.0},
        default_aging_max_hours=24.0,
        duplicate_growth_scale=10.0,
        citizen_signal_score_per_signal=25.0,
    )


@pytest.mark.asyncio
async def test_create_incident(db_session: AsyncSession):
    create_data = IncidentCreate(
        title="Major Water Leakage",
        description="Pipe burst near main junction",
        category="Water Leakage",
        location_lat=17.3850,
        location_lng=78.4867,
        initial_complaint_id="COMP-001",
        evidence_data={"severity_evidence": "HIGH"},
    )

    result = await create_incident(db_session, create_data, priority_config=get_test_config())

    assert result.id is not None
    assert result.title == "Major Water Leakage"
    assert result.complaint_count == 1
    assert result.complaint_ids == ["COMP-001"]
    assert result.priority_level == "HIGH"
    assert result.priority_score == 75.0
    assert result.age_hours >= 0.0


@pytest.mark.asyncio
async def test_merge_complaint_preserves_original_and_recalculates_priority(db_session: AsyncSession):
    test_config = get_test_config()

    # 1. Create initial incident
    create_data = IncidentCreate(
        title="Road Pothole",
        category="Roads",
        initial_complaint_id="COMP-101",
        evidence_data={"severity_evidence": "LOW"},
    )
    inc = await create_incident(db_session, create_data, priority_config=test_config)
    assert inc.priority_level == "LOW"
    assert inc.complaint_count == 1
    assert inc.complaint_ids == ["COMP-101"]

    # 2. Merge second complaint with higher severity evidence
    merge_req = IncidentMergeRequest(
        incident_id=inc.id,
        complaint_id="COMP-102",
        evidence_data={"severity_evidence": "CRITICAL"},
    )
    merged = await merge_complaint(db_session, merge_req, priority_config=test_config)

    # Verify original complaint COMP-101 is preserved and COMP-102 attached
    assert merged.complaint_count == 2
    assert "COMP-101" in merged.complaint_ids
    assert "COMP-102" in merged.complaint_ids
    # Priority recalculated to CRITICAL
    assert merged.priority_level == "CRITICAL"
    assert merged.priority_score == 100.0


@pytest.mark.asyncio
async def test_get_incident_detail(db_session: AsyncSession):
    create_data = IncidentCreate(
        title="Streetlight Failure",
        category="Streetlights",
        initial_complaint_id="COMP-201",
        evidence_data={"severity_evidence": "MEDIUM"},
    )
    inc = await create_incident(db_session, create_data, priority_config=get_test_config())

    detail = await get_incident(db_session, inc.id)

    assert detail.id == inc.id
    assert len(detail.timeline) >= 2  # INCIDENT_CREATED + PRIORITY_CALCULATED
    assert len(detail.priority_history) >= 1
    assert detail.timeline[0].event_type == "INCIDENT_CREATED"


@pytest.mark.asyncio
async def test_list_incidents(db_session: AsyncSession):
    await create_incident(
        db_session,
        IncidentCreate(title="Inc 1", initial_complaint_id="C1"),
    )
    await create_incident(
        db_session,
        IncidentCreate(title="Inc 2", initial_complaint_id="C2"),
    )

    incidents = await list_incidents(db_session)
    assert len(incidents) >= 2
    for item in incidents:
        assert item.age_hours >= 0.0


@pytest.mark.asyncio
async def test_merge_nonexistent_incident(db_session: AsyncSession):
    fake_id = uuid.uuid4()
    req = IncidentMergeRequest(incident_id=fake_id, complaint_id="C99")
    with pytest.raises(IncidentNotFoundError):
        await merge_complaint(db_session, req)
