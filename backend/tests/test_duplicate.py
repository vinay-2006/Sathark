# =============================================================================
# tests.test_duplicate — Unit tests for Duplicate Detection Agent
# =============================================================================
# All tests use mocked EmbeddingService and DuplicateRepository.
# Zero database/API dependencies.
#
# Test groups:
#   TestSchemas           — Pydantic request/response validation
#   TestConstants         — Config values
#   TestExceptions        — Exception hierarchy and status codes
#   TestCandidateIncident — Similarity conversion from cosine distance
#   TestDuplicateService  — Service workflow with mocked dependencies
#   TestNoDuplicate       — No candidates found
#   TestBelowThreshold    — Best match below threshold
#   TestValidation        — Input validation edge cases
#   TestDuplicateAgent    — BaseAgent wrapper
# =============================================================================

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from agents.duplicate.constants import (
    LOCATION_RADIUS_METERS,
    SIMILARITY_THRESHOLD,
)
from agents.duplicate.exceptions import (
    DuplicateDetectionError,
    EmbeddingFailedError,
    InvalidCategoryError,
    InvalidCoordinatesError,
    RepositoryError,
)
from agents.duplicate.schemas import (
    CandidateIncident,
    DuplicateCheckRequest,
    DuplicateCheckResponse,
)
from agents.duplicate.service import DuplicateService


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SAMPLE_TEXT = "Huge pothole near CBIT Main Gate."
SAMPLE_CATEGORY = "Road"
SAMPLE_LAT = 17.392
SAMPLE_LNG = 78.319
MOCK_VECTOR = [0.001 * i for i in range(3072)]
MOCK_EMBEDDING_ID = "embed-uuid-0001"


# ---------------------------------------------------------------------------
# Mock factories
# ---------------------------------------------------------------------------
def _mock_embedding_service(vector=None, fail=False):
    """Return a mock EmbeddingService that returns a fixed vector."""
    svc = AsyncMock()
    if fail:
        svc.embed.side_effect = Exception("Gemini API failure")
    else:
        result = MagicMock()
        result.embedding = vector or MOCK_VECTOR
        result.embedding_id = MOCK_EMBEDDING_ID
        result.dimension = len(result.embedding)
        svc.embed.return_value = result
    return svc


def _mock_repository(candidates=None, fail=False):
    """Return a mock DuplicateRepository."""
    repo = AsyncMock()
    if fail:
        repo.find_candidates.side_effect = RepositoryError(detail="DB error")
    else:
        repo.find_candidates.return_value = candidates or []
    return repo


def _make_request(**kwargs) -> DuplicateCheckRequest:
    """Create a DuplicateCheckRequest with sensible defaults."""
    defaults = {
        "description": SAMPLE_TEXT,
        "category": SAMPLE_CATEGORY,
        "latitude": SAMPLE_LAT,
        "longitude": SAMPLE_LNG,
    }
    defaults.update(kwargs)
    return DuplicateCheckRequest(**defaults)


def _make_candidate(
    incident_id="inc-uuid-001",
    incident_code="INC-102",
    category="Road",
    distance_meters=18.2,
    cosine_distance=0.09,  # similarity = 0.91
) -> CandidateIncident:
    return CandidateIncident(
        incident_id=incident_id,
        incident_code=incident_code,
        category=category,
        distance_meters=distance_meters,
        cosine_distance=cosine_distance,
    )


# ===========================================================================
# SCHEMAS
# ===========================================================================
class TestSchemas:

    def test_request_valid(self):
        req = _make_request()
        assert req.description == SAMPLE_TEXT
        assert req.category == "Road"
        assert req.latitude == SAMPLE_LAT
        assert req.longitude == SAMPLE_LNG

    def test_request_category_normalized(self):
        req = DuplicateCheckRequest(
            description="test", category="  garbage  ",
            latitude=17.0, longitude=78.0,
        )
        assert req.category == "Garbage"

    def test_request_rejects_empty_description(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            DuplicateCheckRequest(
                description="", category="Road",
                latitude=17.0, longitude=78.0,
            )

    def test_request_rejects_bad_latitude(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            DuplicateCheckRequest(
                description="test", category="Road",
                latitude=91.0, longitude=78.0,
            )

    def test_request_rejects_bad_longitude(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            DuplicateCheckRequest(
                description="test", category="Road",
                latitude=17.0, longitude=181.0,
            )

    def test_response_duplicate(self):
        resp = DuplicateCheckResponse(
            incident_exists=True,
            incident_id="INC-102",
            similarity=0.91,
            distance_meters=18.2,
        )
        assert resp.incident_exists is True
        assert resp.incident_id == "INC-102"
        assert resp.similarity == 0.91
        assert resp.distance_meters == 18.2

    def test_response_no_duplicate(self):
        resp = DuplicateCheckResponse(
            incident_exists=False,
            incident_id=None,
            similarity=0.73,
            distance_meters=None,
        )
        assert resp.incident_exists is False
        assert resp.incident_id is None
        assert resp.similarity == 0.73
        assert resp.distance_meters is None


# ===========================================================================
# CONSTANTS
# ===========================================================================
class TestConstants:

    def test_similarity_threshold(self):
        assert SIMILARITY_THRESHOLD == 0.85

    def test_location_radius(self):
        assert LOCATION_RADIUS_METERS == 50.0


# ===========================================================================
# EXCEPTIONS
# ===========================================================================
class TestExceptions:

    def test_base_exception(self):
        exc = DuplicateDetectionError()
        assert exc.status_code == 500
        assert "failed" in str(exc).lower()

    def test_invalid_coordinates(self):
        exc = InvalidCoordinatesError(91.0, 200.0)
        assert exc.status_code == 400
        assert "91" in str(exc)
        assert "200" in str(exc)

    def test_invalid_category(self):
        exc = InvalidCategoryError("")
        assert exc.status_code == 400

    def test_embedding_failed(self):
        exc = EmbeddingFailedError(detail="timeout")
        assert exc.status_code == 502
        assert "timeout" in str(exc)

    def test_repository_error(self):
        exc = RepositoryError(detail="connection refused")
        assert exc.status_code == 500


# ===========================================================================
# CANDIDATE INCIDENT
# ===========================================================================
class TestCandidateIncident:

    def test_similarity_from_cosine_distance(self):
        c = _make_candidate(cosine_distance=0.09)
        assert c.similarity == pytest.approx(0.91, abs=0.001)

    def test_similarity_identical(self):
        c = _make_candidate(cosine_distance=0.0)
        assert c.similarity == pytest.approx(1.0, abs=0.001)

    def test_similarity_opposite(self):
        c = _make_candidate(cosine_distance=2.0)
        assert c.similarity == pytest.approx(0.0, abs=0.001)

    def test_similarity_clamps_negative(self):
        """Cosine distance > 2.0 should clamp to similarity = 0.0."""
        c = _make_candidate(cosine_distance=2.5)
        assert c.similarity == 0.0


# ===========================================================================
# DUPLICATE SERVICE — Duplicate Found
# ===========================================================================
class TestDuplicateFound:

    @pytest.mark.asyncio
    async def test_returns_duplicate_response(self):
        candidate = _make_candidate(cosine_distance=0.09, distance_meters=18.2)
        svc = DuplicateService(
            embedding_service=_mock_embedding_service(),
            repository=_mock_repository(candidates=[candidate]),
        )
        resp = await svc.check(_make_request())
        assert resp.incident_exists is True
        assert resp.incident_id == "INC-102"

    @pytest.mark.asyncio
    async def test_similarity_is_correct(self):
        candidate = _make_candidate(cosine_distance=0.09)
        svc = DuplicateService(
            embedding_service=_mock_embedding_service(),
            repository=_mock_repository(candidates=[candidate]),
        )
        resp = await svc.check(_make_request())
        assert resp.similarity == pytest.approx(0.91, abs=0.01)

    @pytest.mark.asyncio
    async def test_distance_is_returned(self):
        candidate = _make_candidate(distance_meters=18.2)
        svc = DuplicateService(
            embedding_service=_mock_embedding_service(),
            repository=_mock_repository(candidates=[candidate]),
        )
        resp = await svc.check(_make_request())
        assert resp.distance_meters == 18.2

    @pytest.mark.asyncio
    async def test_best_match_is_first_candidate(self):
        """Repository returns candidates sorted by cosine distance ASC."""
        c1 = _make_candidate(incident_code="INC-001", cosine_distance=0.05)  # best
        c2 = _make_candidate(incident_code="INC-002", cosine_distance=0.12)
        svc = DuplicateService(
            embedding_service=_mock_embedding_service(),
            repository=_mock_repository(candidates=[c1, c2]),
        )
        resp = await svc.check(_make_request())
        assert resp.incident_id == "INC-001"

    @pytest.mark.asyncio
    async def test_embedding_service_called_with_description(self):
        emb = _mock_embedding_service()
        svc = DuplicateService(
            embedding_service=emb,
            repository=_mock_repository(candidates=[_make_candidate()]),
        )
        await svc.check(_make_request())
        emb.embed.assert_called_once()
        call_args = emb.embed.call_args
        assert call_args[0][0].text == SAMPLE_TEXT


# ===========================================================================
# DUPLICATE SERVICE — No Duplicate
# ===========================================================================
class TestNoDuplicate:

    @pytest.mark.asyncio
    async def test_no_candidates_returns_false(self):
        svc = DuplicateService(
            embedding_service=_mock_embedding_service(),
            repository=_mock_repository(candidates=[]),
        )
        resp = await svc.check(_make_request())
        assert resp.incident_exists is False
        assert resp.incident_id is None
        assert resp.similarity is None
        assert resp.distance_meters is None

    @pytest.mark.asyncio
    async def test_repository_called_with_correct_args(self):
        repo = _mock_repository(candidates=[])
        svc = DuplicateService(
            embedding_service=_mock_embedding_service(),
            repository=repo,
        )
        req = _make_request()
        await svc.check(req)
        repo.find_candidates.assert_called_once()
        kwargs = repo.find_candidates.call_args.kwargs
        assert kwargs["category"] == "Road"
        assert kwargs["latitude"] == SAMPLE_LAT
        assert kwargs["longitude"] == SAMPLE_LNG
        assert len(kwargs["embedding"]) == 3072


# ===========================================================================
# DUPLICATE SERVICE — Below Threshold
# ===========================================================================
class TestBelowThreshold:

    @pytest.mark.asyncio
    async def test_below_threshold_returns_not_duplicate(self):
        # cosine_distance=0.25 → similarity=0.75 < 0.85
        candidate = _make_candidate(cosine_distance=0.25, distance_meters=30.0)
        svc = DuplicateService(
            embedding_service=_mock_embedding_service(),
            repository=_mock_repository(candidates=[candidate]),
        )
        resp = await svc.check(_make_request())
        assert resp.incident_exists is False
        assert resp.incident_id is None
        assert resp.similarity == pytest.approx(0.75, abs=0.01)
        assert resp.distance_meters is None  # not a dup → no distance

    @pytest.mark.asyncio
    async def test_exactly_at_threshold_is_duplicate(self):
        # cosine_distance=0.15 → similarity=0.85 == threshold
        candidate = _make_candidate(cosine_distance=0.15, incident_code="INC-EDGE")
        svc = DuplicateService(
            embedding_service=_mock_embedding_service(),
            repository=_mock_repository(candidates=[candidate]),
        )
        resp = await svc.check(_make_request())
        assert resp.incident_exists is True
        assert resp.incident_id == "INC-EDGE"


# ===========================================================================
# DUPLICATE SERVICE — Error Handling
# ===========================================================================
class TestErrorHandling:

    @pytest.mark.asyncio
    async def test_embedding_failure_raises(self):
        svc = DuplicateService(
            embedding_service=_mock_embedding_service(fail=True),
            repository=_mock_repository(),
        )
        with pytest.raises(EmbeddingFailedError):
            await svc.check(_make_request())

    @pytest.mark.asyncio
    async def test_repository_failure_raises(self):
        svc = DuplicateService(
            embedding_service=_mock_embedding_service(),
            repository=_mock_repository(fail=True),
        )
        with pytest.raises(RepositoryError):
            await svc.check(_make_request())

    @pytest.mark.asyncio
    async def test_embedding_failure_does_not_call_repo(self):
        repo = _mock_repository()
        svc = DuplicateService(
            embedding_service=_mock_embedding_service(fail=True),
            repository=repo,
        )
        with pytest.raises(EmbeddingFailedError):
            await svc.check(_make_request())
        repo.find_candidates.assert_not_called()


# ===========================================================================
# INPUT VALIDATION
# ===========================================================================
class TestValidation:

    @pytest.mark.asyncio
    async def test_category_title_cased(self):
        repo = _mock_repository(candidates=[])
        svc = DuplicateService(
            embedding_service=_mock_embedding_service(),
            repository=repo,
        )
        req = _make_request(category="garbage")
        await svc.check(req)
        kwargs = repo.find_candidates.call_args.kwargs
        assert kwargs["category"] == "Garbage"


# ===========================================================================
# DUPLICATE AGENT (BaseAgent wrapper)
# ===========================================================================
class TestDuplicateAgent:

    def test_agent_name(self):
        from agents.duplicate.agent import DuplicateAgent
        emb = _mock_embedding_service()
        session = AsyncMock()
        agent = DuplicateAgent(embedding_service=emb, session=session)
        assert agent.name == "DuplicateAgent"

    @pytest.mark.asyncio
    async def test_agent_process_returns_dict(self):
        from agents.duplicate.agent import DuplicateAgent
        from agents.duplicate.service import DuplicateService

        # Patch DuplicateService.check to return a known response
        with patch.object(DuplicateService, "check") as mock_check:
            mock_check.return_value = DuplicateCheckResponse(
                incident_exists=True,
                incident_id="INC-102",
                similarity=0.91,
                distance_meters=18.2,
            )
            emb = _mock_embedding_service()
            session = AsyncMock()
            agent = DuplicateAgent(embedding_service=emb, session=session)
            result = await agent.process({
                "description": SAMPLE_TEXT,
                "category": SAMPLE_CATEGORY,
                "latitude": SAMPLE_LAT,
                "longitude": SAMPLE_LNG,
            })
            assert isinstance(result, dict)
            assert result["incident_exists"] is True
            assert result["incident_id"] == "INC-102"


# ===========================================================================
# INCIDENT MODEL
# ===========================================================================
class TestIncidentModel:

    def test_model_import(self):
        from models.incident import Incident
        assert Incident.__tablename__ == "incidents"

    def test_model_columns(self):
        from models.incident import Incident
        columns = {c.name for c in Incident.__table__.columns}
        expected = {
            "id", "incident_code", "category", "description",
            "status", "latitude", "longitude", "complaint_count",
            "embedding", "created_at", "updated_at",
        }
        assert expected.issubset(columns)
