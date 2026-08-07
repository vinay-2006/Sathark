import uuid
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_api_create_incident_unconfigured(async_client: AsyncClient):
    """With default unconfigured API config, creating incident yields 0 score and LOW level."""
    payload = {
        "title": "Broken Water Pipeline",
        "description": "Clean water flooding street",
        "category": "Water Leakage",
        "initial_complaint_id": "CMP-001",
        "evidence_data": {"severity_evidence": "HIGH"},
    }

    response = await async_client.post("/api/v1/incidents", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert data["success"] is True
    inc = data["data"]
    assert inc["title"] == "Broken Water Pipeline"
    assert inc["complaint_count"] == 1
    # Unconfigured default API config returns score 0.0 and LOW level
    assert inc["priority_level"] == "LOW"
    assert inc["priority_score"] == 0.0
    assert "age_hours" in inc


@pytest.mark.asyncio
async def test_api_merge_complaint(async_client: AsyncClient):
    # 1. Create initial incident
    create_resp = await async_client.post(
        "/api/v1/incidents",
        json={"title": "Drainage Overflow", "initial_complaint_id": "CMP-100"},
    )
    inc_id = create_resp.json()["data"]["id"]

    # 2. Merge complaint with CRITICAL severity
    merge_resp = await async_client.post(
        "/api/v1/incidents/merge",
        json={
            "incident_id": inc_id,
            "complaint_id": "CMP-101",
            "evidence_data": {"severity_evidence": "CRITICAL"},
        },
    )
    assert merge_resp.status_code == 200
    merged_data = merge_resp.json()["data"]

    assert merged_data["complaint_count"] == 2
    assert "CMP-100" in merged_data["complaint_ids"]
    assert "CMP-101" in merged_data["complaint_ids"]
    # Unconfigured API config returns score 0.0 and LOW level
    assert merged_data["priority_level"] == "LOW"
    assert merged_data["priority_score"] == 0.0


@pytest.mark.asyncio
async def test_api_recalculate_priority(async_client: AsyncClient):
    create_resp = await async_client.post(
        "/api/v1/incidents",
        json={"title": "Fallen Tree", "initial_complaint_id": "CMP-200", "evidence_data": {"severity_evidence": "MEDIUM"}},
    )
    inc_id = create_resp.json()["data"]["id"]

    recalc_resp = await async_client.post(
        "/api/v1/incidents/priority",
        json={"incident_id": inc_id, "trigger": "api_test"},
    )
    assert recalc_resp.status_code == 200
    p_out = recalc_resp.json()["data"]
    assert p_out["priority_level"] == "LOW"
    assert p_out["final_score"] == 0.0
    assert p_out["weights_configured"] is False
    assert len(p_out["factor_breakdown"]) == 7  # 7 scored factors


@pytest.mark.asyncio
async def test_api_list_incidents(async_client: AsyncClient):
    await async_client.post("/api/v1/incidents", json={"title": "I1", "initial_complaint_id": "C1"})
    await async_client.post("/api/v1/incidents", json={"title": "I2", "initial_complaint_id": "C2"})

    response = await async_client.get("/api/v1/incidents")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert len(data["data"]) >= 2


@pytest.mark.asyncio
async def test_api_get_incident_detail(async_client: AsyncClient):
    create_resp = await async_client.post(
        "/api/v1/incidents",
        json={"title": "Fire Emergency", "initial_complaint_id": "CMP-300", "evidence_data": {"severity_evidence": "CRITICAL"}},
    )
    inc_id = create_resp.json()["data"]["id"]

    response = await async_client.get(f"/api/v1/incidents/{inc_id}")
    assert response.status_code == 200
    detail = response.json()["data"]

    assert detail["id"] == inc_id
    assert len(detail["timeline"]) >= 2
    assert len(detail["priority_history"]) >= 1


@pytest.mark.asyncio
async def test_api_get_nonexistent_incident(async_client: AsyncClient):
    fake_id = uuid.uuid4()
    response = await async_client.get(f"/api/v1/incidents/{fake_id}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_api_full_lifecycle_and_evidence_preservation(async_client: AsyncClient):
    """
    Integration hardening test across all 5 endpoints:
    POST /incidents -> POST /incidents/merge -> POST /incidents/priority -> GET /incidents -> GET /incidents/{id}
    """
    # 1. POST /api/v1/incidents
    create_payload = {
        "title": "Severe Water Main Rupture",
        "description": "Flooding major road near hospital",
        "category": "Water Leakage",
        "initial_complaint_id": "CMP-LIFE-01",
        "evidence_data": {
            "severity_evidence": "HIGH",
            "infrastructure_evidence": ["City Hospital"],
            "nlp_confidence": 0.94,
        },
    }
    res1 = await async_client.post("/api/v1/incidents", json=create_payload)
    assert res1.status_code == 201
    inc_id = res1.json()["data"]["id"]

    # 2. POST /api/v1/incidents/merge
    merge_payload = {
        "incident_id": inc_id,
        "complaint_id": "CMP-LIFE-02",
        "evidence_data": {
            "citizen_signals_evidence": ["Emergency"],
            "visual_severity_evidence": 90.0,
            "cv_confidence": 0.89,
        },
    }
    res2 = await async_client.post("/api/v1/incidents/merge", json=merge_payload)
    assert res2.status_code == 200
    merged = res2.json()["data"]
    assert merged["complaint_count"] == 2

    # 3. POST /api/v1/incidents/priority
    res3 = await async_client.post(
        "/api/v1/incidents/priority",
        json={"incident_id": inc_id, "trigger": "manual_recalc"},
    )
    assert res3.status_code == 200
    p_out = res3.json()["data"]
    assert p_out["confidence_metadata"]["nlp_confidence"] == 0.94
    assert p_out["confidence_metadata"]["cv_confidence"] == 0.89

    # 4. GET /api/v1/incidents
    res4 = await async_client.get("/api/v1/incidents")
    assert res4.status_code == 200
    inc_list = res4.json()["data"]
    matched = next(i for i in inc_list if i["id"] == inc_id)
    assert matched["complaint_count"] == 2

    # 5. GET /api/v1/incidents/{id}
    res5 = await async_client.get(f"/api/v1/incidents/{inc_id}")
    assert res5.status_code == 200
    detail = res5.json()["data"]
    assert detail["evidence_data"]["severity_evidence"] == "HIGH"
    assert detail["evidence_data"]["citizen_signals_evidence"] == ["Emergency"]
    assert detail["evidence_data"]["visual_severity_evidence"] == 90.0
    # Append-only timeline has events for creation, merge, and priority recalculations
    assert len(detail["timeline"]) >= 3
    # Priority history entries preserved
    assert len(detail["priority_history"]) >= 3

