import uuid
import pytest
from agents.triage.agent import TriageAgent
from agents.triage.schemas import TriageInput


@pytest.mark.asyncio
async def test_triage_action_create_without_target_incident():
    agent = TriageAgent()
    inp = TriageInput(
        complaint_id=uuid.uuid4(),
        title="Burst Pipe",
        category="Water Supply",
        raw_evidence={"severity": "CRITICAL"},
    )
    out = await agent.process(inp)

    assert out.action == "CREATE"
    assert out.target_incident_id is None
    assert out.mapped_evidence_data["severity_evidence"] == "CRITICAL"


@pytest.mark.asyncio
async def test_triage_action_merge_with_explicit_target_incident():
    target_id = uuid.uuid4()
    agent = TriageAgent()
    inp = TriageInput(
        complaint_id=uuid.uuid4(),
        title="Water Overflow",
        target_incident_id=target_id,
        raw_evidence={"visual_severity": 85.0},
    )
    out = await agent.process(inp)

    assert out.action == "MERGE"
    assert out.target_incident_id == target_id
    assert out.mapped_evidence_data["visual_severity_evidence"] == 85.0


@pytest.mark.asyncio
async def test_triage_evidence_field_mapping():
    """TriageAgent maps upstream raw evidence keys into Incident.evidence_data contract keys."""
    agent = TriageAgent()
    raw = {
        "severity": "HIGH",
        "public_impact": {"score": 75.0},
        "duplicate_growth": {"growth_score": 50.0},
        "landmarks": ["City Hospital"],
        "keywords": ["Emergency", "Accident"],
        "visual_severity": {"visual_severity": 90.0},
        "confidence": 0.96,
        "cv_confidence": 0.88,
    }
    inp = TriageInput(
        complaint_id=uuid.uuid4(),
        title="Complex Civic Event",
        raw_evidence=raw,
    )
    out = await agent.process(inp)

    m = out.mapped_evidence_data
    assert m["severity_evidence"] == "HIGH"
    assert m["public_impact_evidence"] == {"score": 75.0}
    assert m["duplicate_growth_evidence"] == {"growth_score": 50.0}
    assert m["infrastructure_evidence"] == ["City Hospital"]
    assert m["citizen_signals_evidence"] == ["Emergency", "Accident"]
    assert m["visual_severity_evidence"] == {"visual_severity": 90.0}
    assert m["nlp_confidence"] == 0.96
    assert m["cv_confidence"] == 0.88
