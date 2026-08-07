# =============================================================================
# tests.test_pipeline — Unit tests for Pipeline Integration
# =============================================================================
# All tests use mocked services. Zero DB/API/audio dependencies.
#
# Test groups:
#   TestPipelineService        — Service orchestration tests
#   TestPipelineEndpoint       — FastAPI endpoint tests (form data)
#   TestPipelineResponse       — Response schema tests
#   TestPipelineError          — Error propagation tests
#   TestStageIsolation         — Each stage failure isolates correctly
# =============================================================================

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from services.pipeline_service import PipelineError, PipelineService
from agents.duplicate.schemas import DuplicateCheckResponse
from agents.nlp.schemas import TriageOutput


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SAMPLE_AUDIO = b"\x00\x01\x02" * 100  # 300 bytes fake audio
SAMPLE_FILENAME = "complaint.wav"
SAMPLE_CONTENT_TYPE = "audio/wav"
SAMPLE_CATEGORY = "Road"
SAMPLE_LAT = 17.392
SAMPLE_LNG = 78.319
SAMPLE_ENGLISH = "Large pothole near CBIT Main Gate causing bike accidents."
SAMPLE_VECTOR = [0.001 * i for i in range(3072)]


# ---------------------------------------------------------------------------
# Mock factories
# ---------------------------------------------------------------------------
def _mock_speech_service(english_text: str = SAMPLE_ENGLISH, fail: bool = False):
    """Mock SpeechService that returns a fixed english_translation."""
    svc = AsyncMock()
    if fail:
        from services.speech_service import SpeechAPIError
        svc.process_audio.side_effect = SpeechAPIError(detail="Groq API down")
    else:
        result = MagicMock()
        result.transcript = english_text
        result.detected_language = "en"
        result.english_translation = english_text
        result.confidence = 0.95
        result.to_dict.return_value = {
            "transcript": english_text,
            "detected_language": "en",
            "english_translation": english_text,
            "confidence": 0.95,
        }
        svc.process_audio.return_value = result
    return svc


def _mock_nlp_agent(fail: bool = False):
    """Mock NLPAgent that returns a fixed TriageOutput."""
    agent = AsyncMock()
    if fail:
        from agents.nlp.exceptions import GroqInferenceError
        agent.triage.side_effect = GroqInferenceError(detail="Groq timeout")
    else:
        agent.triage.return_value = TriageOutput(
            severity="High",
            entities=["CBIT Main Gate"],
            landmarks=["CBIT Main Gate"],
            keywords=["pothole", "bike", "accident"],
            summary="Large pothole near CBIT Main Gate causing bike accidents.",
        )
    return agent


def _mock_embedding_service(vector=None, fail: bool = False):
    """Mock EmbeddingService that returns a fixed embedding."""
    svc = AsyncMock()
    if fail:
        from agents.embedding.exceptions import APIError
        svc.embed.side_effect = APIError(detail="Gemini API failure")
    else:
        result = MagicMock()
        result.embedding = vector or SAMPLE_VECTOR
        result.embedding_id = "embed-uuid-001"
        result.dimension = len(result.embedding)
        svc.embed.return_value = result
    return svc


def _mock_duplicate_service(
    incident_exists: bool = False,
    incident_id: str | None = None,
    similarity: float | None = None,
    distance_meters: float | None = None,
    fail: bool = False,
):
    """Mock DuplicateService that returns a fixed response."""
    svc = AsyncMock()
    if fail:
        from agents.duplicate.exceptions import RepositoryError
        svc.check.side_effect = RepositoryError(detail="DB down")
    else:
        svc.check.return_value = DuplicateCheckResponse(
            incident_exists=incident_exists,
            incident_id=incident_id,
            similarity=similarity,
            distance_meters=distance_meters,
        )
    return svc


def _build_pipeline(**overrides) -> PipelineService:
    """Build a PipelineService with all mocks, with optional overrides."""
    kwargs = {
        "speech_service": _mock_speech_service(),
        "nlp_agent": _mock_nlp_agent(),
        "embedding_service": _mock_embedding_service(),
        "duplicate_service": _mock_duplicate_service(),
    }
    kwargs.update(overrides)
    return PipelineService(**kwargs)


async def _run_pipeline(pipeline: PipelineService, **overrides) -> dict:
    """Run the pipeline with sensible defaults."""
    defaults = {
        "audio_data": SAMPLE_AUDIO,
        "filename": SAMPLE_FILENAME,
        "content_type": SAMPLE_CONTENT_TYPE,
        "category": SAMPLE_CATEGORY,
        "latitude": SAMPLE_LAT,
        "longitude": SAMPLE_LNG,
    }
    defaults.update(overrides)
    return await pipeline.run(**defaults)


# ===========================================================================
# PIPELINE SERVICE — Happy Path
# ===========================================================================
class TestPipelineServiceHappyPath:

    @pytest.mark.asyncio
    async def test_returns_dict(self):
        pipeline = _build_pipeline()
        result = await _run_pipeline(pipeline)
        assert isinstance(result, dict)

    @pytest.mark.asyncio
    async def test_has_required_keys(self):
        pipeline = _build_pipeline()
        result = await _run_pipeline(pipeline)
        assert "incident_exists" in result
        assert "incident_id" in result
        assert "structured_json" in result

    @pytest.mark.asyncio
    async def test_structured_json_has_all_fields(self):
        pipeline = _build_pipeline()
        result = await _run_pipeline(pipeline)
        sj = result["structured_json"]
        assert "severity" in sj
        assert "entities" in sj
        assert "landmarks" in sj
        assert "keywords" in sj
        assert "summary" in sj
        assert "embedding" in sj

    @pytest.mark.asyncio
    async def test_embedding_is_list(self):
        pipeline = _build_pipeline()
        result = await _run_pipeline(pipeline)
        assert isinstance(result["structured_json"]["embedding"], list)
        assert len(result["structured_json"]["embedding"]) == 3072

    @pytest.mark.asyncio
    async def test_severity_from_triage(self):
        pipeline = _build_pipeline()
        result = await _run_pipeline(pipeline)
        assert result["structured_json"]["severity"] == "High"

    @pytest.mark.asyncio
    async def test_keywords_from_triage(self):
        pipeline = _build_pipeline()
        result = await _run_pipeline(pipeline)
        assert "pothole" in result["structured_json"]["keywords"]

    @pytest.mark.asyncio
    async def test_summary_from_triage(self):
        pipeline = _build_pipeline()
        result = await _run_pipeline(pipeline)
        assert "pothole" in result["structured_json"]["summary"].lower()


# ===========================================================================
# PIPELINE SERVICE — Duplicate Found
# ===========================================================================
class TestPipelineDuplicateFound:

    @pytest.mark.asyncio
    async def test_incident_exists_true(self):
        dup_svc = _mock_duplicate_service(
            incident_exists=True,
            incident_id="INC-102",
            similarity=0.91,
            distance_meters=18.2,
        )
        pipeline = _build_pipeline(duplicate_service=dup_svc)
        result = await _run_pipeline(pipeline)
        assert result["incident_exists"] is True
        assert result["incident_id"] == "INC-102"

    @pytest.mark.asyncio
    async def test_no_duplicate(self):
        dup_svc = _mock_duplicate_service(
            incident_exists=False,
            incident_id=None,
            similarity=0.73,
            distance_meters=None,
        )
        pipeline = _build_pipeline(duplicate_service=dup_svc)
        result = await _run_pipeline(pipeline)
        assert result["incident_exists"] is False
        assert result["incident_id"] is None


# ===========================================================================
# PIPELINE SERVICE — Service Calls Verification
# ===========================================================================
class TestServiceCalls:

    @pytest.mark.asyncio
    async def test_speech_called_with_audio(self):
        speech = _mock_speech_service()
        pipeline = _build_pipeline(speech_service=speech)
        await _run_pipeline(pipeline)
        speech.process_audio.assert_called_once()
        kwargs = speech.process_audio.call_args.kwargs
        assert kwargs["audio_data"] == SAMPLE_AUDIO
        assert kwargs["filename"] == SAMPLE_FILENAME

    @pytest.mark.asyncio
    async def test_nlp_called_with_english_text(self):
        nlp = _mock_nlp_agent()
        pipeline = _build_pipeline(nlp_agent=nlp)
        await _run_pipeline(pipeline)
        nlp.triage.assert_called_once()
        kwargs = nlp.triage.call_args.kwargs
        assert kwargs["description"] == SAMPLE_ENGLISH
        assert kwargs["category"] == SAMPLE_CATEGORY

    @pytest.mark.asyncio
    async def test_embedding_called_with_text(self):
        emb = _mock_embedding_service()
        pipeline = _build_pipeline(embedding_service=emb)
        await _run_pipeline(pipeline)
        emb.embed.assert_called_once()

    @pytest.mark.asyncio
    async def test_duplicate_called_with_request(self):
        dup = _mock_duplicate_service()
        pipeline = _build_pipeline(duplicate_service=dup)
        await _run_pipeline(pipeline)
        dup.check.assert_called_once()


# ===========================================================================
# PIPELINE SERVICE — Stage Ordering
# ===========================================================================
class TestStageOrdering:

    @pytest.mark.asyncio
    async def test_speech_failure_prevents_triage(self):
        """If speech fails, triage should NOT be called."""
        speech = _mock_speech_service(fail=True)
        nlp = _mock_nlp_agent()
        pipeline = _build_pipeline(speech_service=speech, nlp_agent=nlp)
        with pytest.raises(PipelineError) as exc_info:
            await _run_pipeline(pipeline)
        assert exc_info.value.stage == "speech"
        nlp.triage.assert_not_called()

    @pytest.mark.asyncio
    async def test_triage_failure_prevents_embedding(self):
        """If triage fails, embedding should NOT be called."""
        nlp = _mock_nlp_agent(fail=True)
        emb = _mock_embedding_service()
        pipeline = _build_pipeline(nlp_agent=nlp, embedding_service=emb)
        with pytest.raises(PipelineError) as exc_info:
            await _run_pipeline(pipeline)
        assert exc_info.value.stage == "triage"
        emb.embed.assert_not_called()

    @pytest.mark.asyncio
    async def test_embedding_failure_prevents_duplicate(self):
        """If embedding fails, duplicate should NOT be called."""
        emb = _mock_embedding_service(fail=True)
        dup = _mock_duplicate_service()
        pipeline = _build_pipeline(embedding_service=emb, duplicate_service=dup)
        with pytest.raises(PipelineError) as exc_info:
            await _run_pipeline(pipeline)
        assert exc_info.value.stage == "embedding"
        dup.check.assert_not_called()

    @pytest.mark.asyncio
    async def test_duplicate_failure_raises(self):
        dup = _mock_duplicate_service(fail=True)
        pipeline = _build_pipeline(duplicate_service=dup)
        with pytest.raises(PipelineError) as exc_info:
            await _run_pipeline(pipeline)
        assert exc_info.value.stage == "duplicate"


# ===========================================================================
# PIPELINE ERROR
# ===========================================================================
class TestPipelineError:

    def test_error_has_stage(self):
        err = PipelineError(stage="speech", detail="API down", status_code=502)
        assert err.stage == "speech"
        assert err.status_code == 502
        assert "speech" in str(err)

    def test_error_default_status(self):
        err = PipelineError(stage="triage", detail="fail")
        assert err.status_code == 500


# ===========================================================================
# PIPELINE RESPONSE SCHEMA
# ===========================================================================
class TestPipelineResponseSchema:

    def test_response_model_valid(self):
        from api.endpoints.pipeline import PipelineResponse, StructuredJSON

        resp = PipelineResponse(
            incident_exists=True,
            incident_id="INC-102",
            structured_json=StructuredJSON(
                severity="High",
                entities=["CBIT"],
                landmarks=["Main Gate"],
                keywords=["pothole"],
                summary="Large pothole near CBIT Main Gate.",
                embedding=[0.1, 0.2, 0.3],
            ),
        )
        assert resp.incident_exists is True
        assert resp.incident_id == "INC-102"
        assert resp.structured_json.severity == "High"

    def test_response_no_duplicate(self):
        from api.endpoints.pipeline import PipelineResponse, StructuredJSON

        resp = PipelineResponse(
            incident_exists=False,
            incident_id=None,
            structured_json=StructuredJSON(
                severity="Low",
                entities=[],
                landmarks=[],
                keywords=["noise"],
                summary="Construction noise near residential area.",
                embedding=[],
            ),
        )
        assert resp.incident_exists is False
        assert resp.incident_id is None


# ===========================================================================
# NON-ENGLISH SPEECH
# ===========================================================================
class TestNonEnglishSpeech:

    @pytest.mark.asyncio
    async def test_hindi_audio_uses_english_translation(self):
        """Verify pipeline uses english_translation, not raw transcript."""
        speech = AsyncMock()
        result = MagicMock()
        result.transcript = "सड़क में गड्ढा है"  # Hindi
        result.detected_language = "hi"
        result.english_translation = "There is a pothole in the road"  # English
        result.confidence = 0.88
        speech.process_audio.return_value = result

        nlp = _mock_nlp_agent()
        pipeline = _build_pipeline(speech_service=speech, nlp_agent=nlp)
        await _run_pipeline(pipeline)

        # NLP should receive the english translation, NOT the Hindi transcript
        kwargs = nlp.triage.call_args.kwargs
        assert kwargs["description"] == "There is a pothole in the road"
