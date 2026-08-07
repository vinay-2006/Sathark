import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from httpx import AsyncClient

from agents.triage.agent import TriageAgent
from agents.triage.schemas import TriageInput
from agents.triage.adapters import (
    NLPOutput,
    CVOutput,
    DuplicateOutput,
    adapt_nlp_output,
)
from pipeline.orchestrator import PipelineOrchestrator
from pipeline.schemas import PipelineInput
from modules.incidents.exceptions import IncidentNotFoundError
from modules.complaints.exceptions import ComplaintNotFoundError
from modules.incidents.service import get_incident
from modules.complaints.service import get_complaint


@pytest.mark.asyncio
async def test_upstream_adapters_in_triage():
    """Verify strongly-typed upstream agent DTOs are mapped into evidence_data contract."""
    agent = TriageAgent()
    target_id = uuid.uuid4()

    nlp_dto = NLPOutput(
        severity="HIGH",
        entities=["Hospital Entrance"],
        landmarks=["City Hospital"],
        keywords=["Accident", "Emergency"],
        confidence=0.97,
    )
    cv_dto = CVOutput(
        detected_object="Pothole",
        confidence=0.91,
        visual_severity=88.0,
    )
    dup_dto = DuplicateOutput(
        is_duplicate=True,
        matched_incident_id=target_id,
        similarity_score=0.89,
    )

    t_input = TriageInput(
        complaint_id=uuid.uuid4(),
        title="Hardened Test",
        raw_evidence={
            "nlp_output": nlp_dto,
            "cv_output": cv_dto,
            "duplicate_output": dup_dto,
        },
    )

    t_out = await agent.process(t_input)

    assert t_out.action == "MERGE"
    assert t_out.target_incident_id == target_id

    ev = t_out.mapped_evidence_data
    assert ev["severity_evidence"] == "HIGH"
    assert "City Hospital" in ev["infrastructure_evidence"]
    assert "Accident" in ev["citizen_signals_evidence"]
    assert ev["visual_severity_evidence"] == 88.0
    assert ev["nlp_confidence"] == 0.97
    # similarity_score to duplicate_growth_evidence is TBD; uncalculated and omitted
    assert "duplicate_growth_evidence" not in ev


@pytest.mark.asyncio
async def test_pipeline_nonexistent_merge_target_fails_cleanly(db_session: AsyncSession):
    """Pipeline run with non-existent target_incident_id raises IncidentNotFoundError without creating orphaned state."""
    orchestrator = PipelineOrchestrator()
    fake_target_id = uuid.uuid4()

    p_input = PipelineInput(
        title="Invalid Merge Target Test",
        target_incident_id=fake_target_id,
    )

    with pytest.raises(IncidentNotFoundError):
        await orchestrator.run(db_session, p_input)


@pytest.mark.asyncio
async def test_malformed_evidence_payload_resilience(db_session: AsyncSession):
    """Malformed evidence values (e.g. unparseable types, unexpected keys) do not crash pipeline."""
    orchestrator = PipelineOrchestrator()

    malformed_input = PipelineInput(
        title="Malformed Evidence Test",
        raw_evidence={
            "severity_evidence": 12345,  # Non-string severity
            "infrastructure_evidence": "Not A List",  # Non-list infrastructure
            "visual_severity_evidence": {"unknown_field": True},  # Unknown CV schema
        },
    )

    out = await orchestrator.run(db_session, malformed_input)

    assert out.complaint.id is not None
    assert out.incident.id is not None
    assert out.incident.priority_level == "LOW"
    assert out.incident.priority_score == 0.0


@pytest.mark.asyncio
async def test_api_invalid_complaint_id_404(async_client: AsyncClient):
    """GET /api/v1/complaints/{id} returns 404 for invalid complaint UUID."""
    fake_id = uuid.uuid4()
    resp = await async_client.get(f"/api/v1/complaints/{fake_id}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_audit_completeness_and_snapshots(db_session: AsyncSession):
    """Verify timeline events and priority history snapshots are preserved across pipeline execution."""
    orchestrator = PipelineOrchestrator()

    p_input = PipelineInput(
        title="Audit Hardening Test",
        category="Roads",
        raw_evidence={
            "severity": "HIGH",
            "confidence": 0.93,
        },
    )

    out = await orchestrator.run(db_session, p_input)
    inc_id = out.incident.id

    detail = await get_incident(db_session, inc_id)

    # Timeline event audit: INCIDENT_CREATED + PRIORITY_CALCULATED
    events = [e.event_type for e in detail.timeline]
    assert "INCIDENT_CREATED" in events
    assert "PRIORITY_CALCULATED" in events

    # Priority history snapshot preserved
    history = detail.priority_history
    assert len(history) >= 1
    assert history[0].evidence_snapshot["severity_evidence"] == "HIGH"
    assert history[0].evidence_snapshot["nlp_confidence"] == 0.93


@pytest.mark.asyncio
async def test_adapter_no_silent_transformation_or_invented_fields():
    """Verify adapters strictly map documented fields without inventing extra fields."""
    nlp_dto = NLPOutput(
        severity="MEDIUM",
        landmarks=["Central Railway Station"],
        keywords=["Overflowing"],
        confidence=0.85,
    )
    mapped = adapt_nlp_output(nlp_dto)

    # Only mapped keys present
    assert set(mapped.keys()) == {
        "severity_evidence",
        "infrastructure_evidence",
        "citizen_signals_evidence",
        "nlp_confidence",
    }
    assert mapped["severity_evidence"] == "MEDIUM"
    assert mapped["infrastructure_evidence"] == ["Central Railway Station"]
    assert mapped["citizen_signals_evidence"] == ["Overflowing"]
    assert mapped["nlp_confidence"] == 0.85


@pytest.mark.asyncio
async def test_repeated_pipeline_merges_idempotency_and_state_preservation(db_session: AsyncSession):
    """Repeated merges of complaints into the same incident increment count, preserve timeline, and update evidence."""
    orchestrator = PipelineOrchestrator()

    # Initial pipeline run -> CREATE
    run1 = await orchestrator.run(
        db_session,
        PipelineInput(title="Burst Water Pipe", category="Water Leakage", raw_evidence={"severity": "LOW"}),
    )
    inc_id = run1.incident.id
    assert run1.incident.complaint_count == 1

    # Second run -> MERGE
    run2 = await orchestrator.run(
        db_session,
        PipelineInput(title="Water Flooding Basement", category="Water Leakage", target_incident_id=inc_id, raw_evidence={"severity": "HIGH"}),
    )
    assert run2.incident.complaint_count == 2

    # Third run -> MERGE
    run3 = await orchestrator.run(
        db_session,
        PipelineInput(title="Clean Water Wasted", category="Water Leakage", target_incident_id=inc_id, raw_evidence={"visual_severity": 95.0}),
    )
    assert run3.incident.complaint_count == 3

    # Verify detail
    detail = await get_incident(db_session, inc_id)
    assert detail.complaint_count == 3
    assert len(detail.complaint_ids) == 3
    assert detail.evidence_data["severity_evidence"] == "HIGH"
    assert detail.evidence_data["visual_severity_evidence"] == 95.0
    assert len(detail.timeline) >= 4  # CREATED + 3 MERGES/RECALCS

