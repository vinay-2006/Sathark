import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from httpx import AsyncClient

from pipeline.orchestrator import PipelineOrchestrator
from pipeline.schemas import PipelineInput
from agents.priority.constants import PriorityEngineConfig
from modules.incidents.service import get_incident
from modules.complaints.service import get_complaint


def _pipeline_test_priority_config() -> PriorityEngineConfig:
    return PriorityEngineConfig(
        factor_weights={
            "severity": 0.50,
            "public_impact": 0.0,
            "duplicate_growth": 0.0,
            "aging": 0.0,
            "critical_infrastructure": 0.50,
            "citizen_signals": 0.0,
            "visual_severity": 0.0,
        },
        severity_score_map={"CRITICAL": 100.0, "HIGH": 75.0, "MEDIUM": 50.0, "LOW": 25.0},
        infrastructure_tier_scores={"HIGH": 100.0, "MEDIUM": 50.0},
    )


@pytest.mark.asyncio
async def test_pipeline_e2e_create_flow(db_session: AsyncSession):
    """Pipeline E2E CREATE: Complaint -> Triage -> New Incident -> Priority -> Link."""
    orchestrator = PipelineOrchestrator()
    config = _pipeline_test_priority_config()

    p_input = PipelineInput(
        title="Major Gas Leakage Near Hospital",
        description="Strong gas odor near main entrance",
        category="Public Safety",
        location_lat=17.4000,
        location_lng=78.4700,
        address="Near City Hospital",
        ward="Ward 5",
        raw_evidence={
            "severity": "CRITICAL",
            "landmarks": ["City Hospital"],
            "confidence": 0.98,
        },
    )

    out = await orchestrator.run(db_session, p_input, priority_config=config)

    # 1. Complaint created and linked
    assert out.complaint.id is not None
    assert out.complaint.incident_id == out.incident.id

    # 2. Triage performed CREATE
    assert out.triage.action == "CREATE"

    # 3. Incident created with mapped evidence
    assert out.incident.id is not None
    assert out.incident.title == "Major Gas Leakage Near Hospital"
    assert out.incident.complaint_count == 1

    # 4. Priority calculated: CRITICAL severity (100*0.5) + HIGH infra hospital (100*0.5) = 100 -> CRITICAL
    assert out.incident.priority_level == "CRITICAL"
    assert out.incident.priority_score == 100.0

    # 5. Database state verified
    inc_detail = await get_incident(db_session, out.incident.id)
    assert len(inc_detail.timeline) >= 2  # INCIDENT_CREATED + PRIORITY_CALCULATED
    assert len(inc_detail.priority_history) >= 1
    assert inc_detail.evidence_data["severity_evidence"] == "CRITICAL"
    assert inc_detail.evidence_data["infrastructure_evidence"] == ["City Hospital"]


@pytest.mark.asyncio
async def test_pipeline_e2e_merge_flow(db_session: AsyncSession):
    """Pipeline E2E MERGE: Initial Incident -> Pipeline run with target_incident_id -> Merge -> Priority Recalc."""
    orchestrator = PipelineOrchestrator()
    config = _pipeline_test_priority_config()

    # Step 1: Create initial incident via pipeline
    init_input = PipelineInput(
        title="Road Surface Collapse",
        category="Roads",
        raw_evidence={"severity": "LOW"},
    )
    init_out = await orchestrator.run(db_session, init_input, priority_config=config)
    inc_id = init_out.incident.id
    assert init_out.incident.priority_level == "LOW"

    # Step 2: Merge second complaint via pipeline specifying target_incident_id
    merge_input = PipelineInput(
        title="Vehicle Damaged by Road Collapse",
        category="Roads",
        target_incident_id=inc_id,
        raw_evidence={"severity": "CRITICAL"},
    )
    merge_out = await orchestrator.run(db_session, merge_input, priority_config=config)

    # 1. Complaint linked to existing incident
    assert merge_out.complaint.incident_id == inc_id

    # 2. Triage performed MERGE
    assert merge_out.triage.action == "MERGE"
    assert merge_out.triage.target_incident_id == inc_id

    # 3. Incident updated: complaint count 2, priority recalculated to CRITICAL
    assert merge_out.incident.id == inc_id
    assert merge_out.incident.complaint_count == 2
    assert merge_out.incident.priority_level == "MEDIUM"
    assert merge_out.incident.priority_score == 50.0  # CRITICAL severity (100 * 0.5) = 50.0 -> MEDIUM

    # 4. Evidence preserved & merged
    inc_detail = await get_incident(db_session, inc_id)
    assert inc_detail.evidence_data["severity_evidence"] == "CRITICAL"
    assert len(inc_detail.timeline) >= 3  # INCIDENT_CREATED, PRIORITY_CALCULATED, COMPLAINT_MERGED, PRIORITY_CHANGED
    assert len(inc_detail.priority_history) >= 2


@pytest.mark.asyncio
async def test_api_pipeline_run_endpoint(async_client: AsyncClient):
    """Integration test for POST /api/v1/pipeline/run HTTP endpoint."""
    payload = {
        "title": "Flooded Underpass",
        "category": "Flood",
        "raw_evidence": {"severity_evidence": "HIGH"},
    }

    response = await async_client.post("/api/v1/pipeline/run", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert data["success"] is True
    out = data["data"]

    assert out["complaint"]["id"] is not None
    assert out["triage"]["action"] == "CREATE"
    assert out["incident"]["id"] is not None
    assert out["complaint"]["incident_id"] == out["incident"]["id"]
