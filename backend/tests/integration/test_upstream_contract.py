import uuid
import pytest
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from httpx import AsyncClient

from modules.incidents.schemas import IncidentCreate, IncidentMergeRequest
from modules.incidents.service import create_incident, merge_complaint, get_incident
from agents.priority.constants import PriorityEngineConfig
from agents.priority.schemas import PriorityInput
from agents.priority.engine import PriorityEngine


def _explicit_contract_config() -> PriorityEngineConfig:
    return PriorityEngineConfig(
        factor_weights={
            "severity": 0.20,
            "public_impact": 0.20,
            "duplicate_growth": 0.15,
            "aging": 0.15,
            "critical_infrastructure": 0.10,
            "citizen_signals": 0.10,
            "visual_severity": 0.10,
        },
        severity_score_map={"CRITICAL": 100.0, "HIGH": 75.0, "MEDIUM": 50.0, "LOW": 25.0},
        public_impact_score_map={"HIGH": 100.0, "MEDIUM": 50.0, "LOW": 25.0},
        infrastructure_tier_scores={"HIGH": 100.0, "MEDIUM": 50.0},
        default_aging_max_hours=24.0,
        duplicate_growth_scale=10.0,
        citizen_signal_score_per_signal=25.0,
    )


@pytest.mark.asyncio
async def test_evidence_storage_and_pass_through_on_creation(db_session: AsyncSession):
    """Verify create_incident stores upstream evidence without alteration or invention."""
    upstream_payload = {
        "severity_evidence": "HIGH",
        "public_impact_evidence": {"score": 80.0},
        "duplicate_growth_evidence": {"growth_score": 60.0},
        "infrastructure_evidence": ["City Hospital"],
        "citizen_signals_evidence": ["Emergency", "Accident"],
        "visual_severity_evidence": {"visual_severity": 90.0},
        "nlp_confidence": 0.95,
        "cv_confidence": 0.88,
    }

    create_data = IncidentCreate(
        title="Major Junction Collision",
        category="Public Safety",
        initial_complaint_id="CMP-EVID-001",
        evidence_data=upstream_payload,
    )

    config = _explicit_contract_config()
    result = await create_incident(db_session, create_data, priority_config=config)

    # 1. Stored evidence in DB matches exact upstream payload
    stored_detail = await get_incident(db_session, result.id)
    assert stored_detail.evidence_data == upstream_payload

    # 2. Priority calculation consumed stored payload without altering values
    assert result.priority_score > 0.0
    assert stored_detail.priority_history[0].evidence_snapshot["nlp_confidence"] == 0.95
    assert stored_detail.priority_history[0].evidence_snapshot["cv_confidence"] == 0.88


@pytest.mark.asyncio
async def test_evidence_storage_and_pass_through_on_merge(db_session: AsyncSession):
    """Verify merge_complaint merges new evidence fields without modifying existing ones."""
    config = _explicit_contract_config()

    # Initial creation with partial evidence
    init_payload = {
        "severity_evidence": "MEDIUM",
        "nlp_confidence": 0.70,
    }
    inc = await create_incident(
        db_session,
        IncidentCreate(title="Road Hazard", initial_complaint_id="CMP-M1", evidence_data=init_payload),
        priority_config=config,
    )

    # Merge additional complaint evidence
    merge_payload = {
        "severity_evidence": "CRITICAL",  # Updated severity
        "visual_severity_evidence": {"visual_severity": 95.0},
        "cv_confidence": 0.92,
    }

    merged = await merge_complaint(
        db_session,
        IncidentMergeRequest(incident_id=inc.id, complaint_id="CMP-M2", evidence_data=merge_payload),
        priority_config=config,
    )

    detail = await get_incident(db_session, inc.id)

    # Original nlp_confidence preserved, updated severity_evidence and new cv_confidence added
    assert detail.evidence_data["nlp_confidence"] == 0.70
    assert detail.evidence_data["severity_evidence"] == "CRITICAL"
    assert detail.evidence_data["cv_confidence"] == 0.92
    assert detail.evidence_data["visual_severity_evidence"] == {"visual_severity": 95.0}


@pytest.mark.asyncio
async def test_api_stores_evidence_unchanged(async_client: AsyncClient):
    """API endpoint stores supplied evidence payload unchanged."""
    upstream_payload = {
        "severity_evidence": "HIGH",
        "citizen_signals_evidence": ["Accident"],
        "nlp_confidence": 0.91,
    }
    resp = await async_client.post(
        "/api/v1/incidents",
        json={
            "title": "Unchanged Contract Test",
            "initial_complaint_id": "CMP-API-99",
            "evidence_data": upstream_payload,
        },
    )
    assert resp.status_code == 201
    inc_id = resp.json()["data"]["id"]

    detail_resp = await async_client.get(f"/api/v1/incidents/{inc_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["data"]["evidence_data"] == upstream_payload
