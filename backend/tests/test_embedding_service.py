# =============================================================================
# tests.test_embedding_service — Unit tests for Gemini EmbeddingService
# =============================================================================
# All tests use:
#   - MockEmbeddingProvider  — zero network/API dependencies
#   - MockAsyncSession       — zero database dependencies
#
# Test groups:
#   TestHappyPath            — full embed + persist flow
#   TestEmptyText            — input validation
#   TestAPIFailure           — Gemini API error
#   TestTimeoutFailure       — Gemini request timeout
#   TestInvalidResponse      — malformed API response
#   TestDatabaseFailure      — PostgreSQL commit failure + rollback
#   TestEmbeddingProvider    — ABC contract
#   TestGeminiProvider       — unit tests for GeminiProvider response parsing
#   TestSchemas              — Pydantic schema validation
# =============================================================================

from __future__ import annotations

import pytest

from agents.embedding.exceptions import (
    APIError,
    DatabaseError,
    EmptyTextError,
    InvalidResponseError,
    TextTooLongError,
    TimeoutError,
)
from agents.embedding.provider import EmbeddingProvider
from agents.embedding.schemas import (
    EmbeddingInput,
    EmbeddingMetadata,
    EmbeddingResult,
    GEMINI_EMBEDDING_DIMENSION,
)
from services.embedding_service import EmbeddingService

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SAMPLE_TEXT = "Large pothole near CBIT Main Gate causing bike accidents."
MOCK_UUID = "550e8400-e29b-41d4-a716-446655440000"
MOCK_VECTOR = [0.001 * i for i in range(GEMINI_EMBEDDING_DIMENSION)]  # 3072 floats


# ---------------------------------------------------------------------------
# Mock provider
# ---------------------------------------------------------------------------
class MockEmbeddingProvider(EmbeddingProvider):
    """
    Controllable mock — never calls Gemini API.

    Failure modes:
        api_failure      → raises APIError
        timeout_failure  → raises TimeoutError
        invalid_response → raises InvalidResponseError
    """

    def __init__(
        self,
        vector: list[float] | None = None,
        api_failure: bool = False,
        timeout_failure: bool = False,
        invalid_response: bool = False,
    ) -> None:
        self._vector = vector or MOCK_VECTOR
        self._api_failure = api_failure
        self._timeout_failure = timeout_failure
        self._invalid_response = invalid_response

    @property
    def dimension(self) -> int:
        return GEMINI_EMBEDDING_DIMENSION

    @property
    def model_name(self) -> str:
        return "gemini-embedding-001"

    async def encode_many(
        self, texts: list[str]
    ) -> list[list[float] | Exception]:
        results: list[list[float] | Exception] = []
        for text in texts:
            try:
                vec = await self.encode(text)
                results.append(vec)
            except Exception as exc:
                results.append(exc)
        return results

    async def encode(self, text: str) -> list[float]:
        if self._api_failure:
            raise APIError(detail="intentional API failure")
        if self._timeout_failure:
            raise TimeoutError(timeout_s=30.0)
        if self._invalid_response:
            raise InvalidResponseError(detail="Response missing 'embedding' field.")
        return self._vector


# ---------------------------------------------------------------------------
# Mock async session
# ---------------------------------------------------------------------------
class MockAsyncSession:
    """Minimal async session mock."""

    def __init__(self, should_fail_commit: bool = False) -> None:
        self._should_fail_commit = should_fail_commit
        self.added: list = []
        self.committed = False
        self.rolled_back = False
        self.refreshed: list = []

    def add(self, obj) -> None:
        obj.id = MOCK_UUID
        self.added.append(obj)

    async def commit(self) -> None:
        if self._should_fail_commit:
            from sqlalchemy.exc import SQLAlchemyError
            raise SQLAlchemyError("intentional DB failure")
        self.committed = True

    async def rollback(self) -> None:
        self.rolled_back = True

    async def refresh(self, obj) -> None:
        self.refreshed.append(obj)


# ---------------------------------------------------------------------------
# Fixture factory
# ---------------------------------------------------------------------------
def _make_service(
    vector: list[float] | None = None,
    api_failure: bool = False,
    timeout_failure: bool = False,
    invalid_response: bool = False,
    db_failure: bool = False,
) -> tuple[EmbeddingService, MockAsyncSession]:
    provider = MockEmbeddingProvider(
        vector=vector,
        api_failure=api_failure,
        timeout_failure=timeout_failure,
        invalid_response=invalid_response,
    )
    session = MockAsyncSession(should_fail_commit=db_failure)
    return EmbeddingService(provider=provider, session=session), session


# ===========================================================================
# HAPPY PATH
# ===========================================================================
class TestHappyPath:

    @pytest.mark.asyncio
    async def test_returns_embedding_result_instance(self):
        service, _ = _make_service()
        result = await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        assert isinstance(result, EmbeddingResult)

    @pytest.mark.asyncio
    async def test_embedding_id_non_empty_string(self):
        service, _ = _make_service()
        result = await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        assert isinstance(result.embedding_id, str)
        assert len(result.embedding_id) > 0

    @pytest.mark.asyncio
    async def test_dimension_is_3072(self):
        service, _ = _make_service()
        result = await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        assert result.dimension == GEMINI_EMBEDDING_DIMENSION

    @pytest.mark.asyncio
    async def test_dimension_matches_vector_length(self):
        service, _ = _make_service()
        result = await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        assert result.dimension == len(result.embedding)

    @pytest.mark.asyncio
    async def test_embedding_is_list_of_floats(self):
        service, _ = _make_service()
        result = await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        assert isinstance(result.embedding, list)
        assert all(isinstance(v, float) for v in result.embedding)

    @pytest.mark.asyncio
    async def test_session_committed(self):
        service, session = _make_service()
        await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        assert session.committed is True

    @pytest.mark.asyncio
    async def test_one_record_added(self):
        service, session = _make_service()
        await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        assert len(session.added) == 1

    @pytest.mark.asyncio
    async def test_complaint_id_on_record(self):
        service, session = _make_service()
        cid = "cid-abc-123"
        await service.embed(EmbeddingInput(text=SAMPLE_TEXT, complaint_id=cid))
        assert session.added[0].complaint_id == cid

    @pytest.mark.asyncio
    async def test_no_complaint_id_stores_none(self):
        service, session = _make_service()
        await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        assert session.added[0].complaint_id is None

    @pytest.mark.asyncio
    async def test_source_text_on_record(self):
        service, session = _make_service()
        await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        assert session.added[0].source_text == SAMPLE_TEXT

    @pytest.mark.asyncio
    async def test_model_name_on_record(self):
        service, session = _make_service()
        await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        assert session.added[0].model_name == "gemini-embedding-001"


# ===========================================================================
# EMPTY TEXT REJECTION
# ===========================================================================
class TestEmptyText:

    @pytest.mark.asyncio
    async def test_whitespace_only_raises_empty_text_error(self):
        service, _ = _make_service()
        with pytest.raises(EmptyTextError):
            await service.embed(EmbeddingInput(text="   "))

    @pytest.mark.asyncio
    async def test_newline_tab_raises_empty_text_error(self):
        service, _ = _make_service()
        with pytest.raises(EmptyTextError):
            await service.embed(EmbeddingInput(text="\n\t"))

    @pytest.mark.asyncio
    async def test_empty_string_rejected_by_pydantic(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            EmbeddingInput(text="")

    @pytest.mark.asyncio
    async def test_no_db_interaction_on_empty_text(self):
        service, session = _make_service()
        try:
            await service.embed(EmbeddingInput(text="  "))
        except EmptyTextError:
            pass
        assert len(session.added) == 0
        assert session.committed is False


# ===========================================================================
# API FAILURE
# ===========================================================================
class TestAPIFailure:

    @pytest.mark.asyncio
    async def test_api_failure_raises_api_error(self):
        service, _ = _make_service(api_failure=True)
        with pytest.raises(APIError):
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))

    @pytest.mark.asyncio
    async def test_api_failure_does_not_commit(self):
        service, session = _make_service(api_failure=True)
        try:
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        except APIError:
            pass
        assert session.committed is False

    @pytest.mark.asyncio
    async def test_api_failure_does_not_persist(self):
        service, session = _make_service(api_failure=True)
        try:
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        except APIError:
            pass
        assert len(session.added) == 0

    def test_api_error_status_code(self):
        err = APIError(detail="quota exceeded")
        assert err.status_code == 502


# ===========================================================================
# TIMEOUT FAILURE
# ===========================================================================
class TestTimeoutFailure:

    @pytest.mark.asyncio
    async def test_timeout_raises_timeout_error(self):
        service, _ = _make_service(timeout_failure=True)
        with pytest.raises(TimeoutError):
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))

    @pytest.mark.asyncio
    async def test_timeout_does_not_commit(self):
        service, session = _make_service(timeout_failure=True)
        try:
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        except TimeoutError:
            pass
        assert session.committed is False

    def test_timeout_error_status_code(self):
        err = TimeoutError(timeout_s=30.0)
        assert err.status_code == 504

    def test_timeout_error_message_includes_duration(self):
        err = TimeoutError(timeout_s=15.0)
        assert "15.0" in str(err)


# ===========================================================================
# INVALID RESPONSE
# ===========================================================================
class TestInvalidResponse:

    @pytest.mark.asyncio
    async def test_invalid_response_raises_error(self):
        service, _ = _make_service(invalid_response=True)
        with pytest.raises(InvalidResponseError):
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))

    @pytest.mark.asyncio
    async def test_invalid_response_does_not_commit(self):
        service, session = _make_service(invalid_response=True)
        try:
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        except InvalidResponseError:
            pass
        assert session.committed is False

    def test_invalid_response_status_code(self):
        err = InvalidResponseError(detail="missing embedding field")
        assert err.status_code == 502


# ===========================================================================
# DATABASE FAILURE
# ===========================================================================
class TestDatabaseFailure:

    @pytest.mark.asyncio
    async def test_db_failure_raises_database_error(self):
        service, _ = _make_service(db_failure=True)
        with pytest.raises(DatabaseError):
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))

    @pytest.mark.asyncio
    async def test_db_failure_triggers_rollback(self):
        service, session = _make_service(db_failure=True)
        try:
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        except DatabaseError:
            pass
        assert session.rolled_back is True

    @pytest.mark.asyncio
    async def test_db_failure_not_committed(self):
        service, session = _make_service(db_failure=True)
        try:
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        except DatabaseError:
            pass
        assert session.committed is False

    def test_database_error_status_code(self):
        err = DatabaseError(detail="connection refused")
        assert err.status_code == 500


# ===========================================================================
# PROVIDER CONTRACT
# ===========================================================================
class TestEmbeddingProvider:

    def test_abstract_provider_cannot_be_instantiated(self):
        with pytest.raises(TypeError):
            EmbeddingProvider()  # type: ignore[abstract]

    def test_mock_provider_dimension_is_3072(self):
        p = MockEmbeddingProvider()
        assert p.dimension == GEMINI_EMBEDDING_DIMENSION

    def test_mock_provider_model_name(self):
        p = MockEmbeddingProvider()
        assert p.model_name == "gemini-embedding-001"

    @pytest.mark.asyncio
    async def test_health_check_default_true(self):
        p = MockEmbeddingProvider()
        assert await p.health_check() is True


# ===========================================================================
# GEMINI PROVIDER — response parsing (no network call)
# ===========================================================================
class TestGeminiProviderParsing:
    """Unit-test GeminiProvider._parse_response() in isolation."""

    def _make_provider(self) -> object:
        """Return a GeminiProvider with a dummy key (no API calls made)."""
        from agents.embedding.gemini_provider import GeminiProvider
        return GeminiProvider(api_key="dummy-key-for-parsing-tests")

    def test_parse_dict_response(self):
        p = self._make_provider()
        vector = [0.1] * GEMINI_EMBEDDING_DIMENSION
        result = p._parse_response({"embedding": vector})
        assert len(result) == GEMINI_EMBEDDING_DIMENSION
        assert all(isinstance(v, float) for v in result)

    def test_parse_attribute_response(self):
        """Handles SDK object with .embedding attribute."""
        p = self._make_provider()
        vector = [0.2] * GEMINI_EMBEDDING_DIMENSION

        class FakeResult:
            embedding = vector

        result = p._parse_response(FakeResult())
        assert len(result) == GEMINI_EMBEDDING_DIMENSION

    def test_missing_embedding_field_raises_invalid_response(self):
        p = self._make_provider()
        with pytest.raises(InvalidResponseError):
            p._parse_response({"other_field": "data"})

    def test_none_embedding_raises_invalid_response(self):
        p = self._make_provider()
        with pytest.raises(InvalidResponseError):
            p._parse_response({"embedding": None})

    def test_empty_list_embedding_raises_invalid_response(self):
        p = self._make_provider()
        with pytest.raises(InvalidResponseError):
            p._parse_response({"embedding": []})

    def test_unknown_type_raises_invalid_response(self):
        p = self._make_provider()
        with pytest.raises(InvalidResponseError):
            p._parse_response("raw string response")

    def test_coerces_ints_to_floats(self):
        """Integer values in the embedding should be coerced to float."""
        p = self._make_provider()
        vector = list(range(GEMINI_EMBEDDING_DIMENSION))  # ints
        result = p._parse_response({"embedding": vector})
        assert all(isinstance(v, float) for v in result)


# ===========================================================================
# SCHEMA VALIDATION
# ===========================================================================
class TestSchemas:

    def test_embedding_input_rejects_empty_string(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            EmbeddingInput(text="")

    def test_embedding_input_rejects_too_long(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            EmbeddingInput(text="x" * 10_001)

    def test_complaint_id_optional(self):
        ei = EmbeddingInput(text="test complaint text here ok")
        assert ei.complaint_id is None

    def test_embedding_result_fields(self):
        r = EmbeddingResult(
            embedding_id="abc-uuid",
            dimension=GEMINI_EMBEDDING_DIMENSION,
            embedding=MOCK_VECTOR,
        )
        assert r.embedding_id == "abc-uuid"
        assert r.dimension == GEMINI_EMBEDDING_DIMENSION
        assert len(r.embedding) == GEMINI_EMBEDDING_DIMENSION

    def test_gemini_dimension_constant_is_3072(self):
        assert GEMINI_EMBEDDING_DIMENSION == 3072

    def test_embedding_result_metadata_optional(self):
        """Existing callers can create EmbeddingResult without metadata."""
        r = EmbeddingResult(
            embedding_id="no-meta",
            dimension=3072,
            embedding=MOCK_VECTOR,
        )
        assert r.metadata is None


# ===========================================================================
# EMBEDDING METADATA (Task 7)
# ===========================================================================
class TestEmbeddingMetadata:

    def test_metadata_build_fields(self):
        meta = EmbeddingMetadata.build(
            dimension=3072,
            latency_ms=514.2,
            cached=False,
            retry_count=1,
            model="gemini-embedding-001",
        )
        assert meta.dimension == 3072
        assert meta.latency_ms == 514.2
        assert meta.cached is False
        assert meta.retry_count == 1
        assert meta.model == "gemini-embedding-001"
        assert meta.created_at  # non-empty ISO timestamp

    def test_metadata_cached_flag(self):
        meta = EmbeddingMetadata.build(
            dimension=3072, latency_ms=0.0, cached=True,
            retry_count=0, model="gemini-embedding-001",
        )
        assert meta.cached is True
        assert meta.latency_ms == 0.0

    def test_metadata_latency_rounded(self):
        meta = EmbeddingMetadata.build(
            dimension=3072, latency_ms=123.456789,
            cached=False, retry_count=0, model="m",
        )
        assert meta.latency_ms == 123.46  # rounded to 2dp


# ===========================================================================
# EMBED_MANY — batch (Task 6)
# ===========================================================================
class TestEmbedMany:

    @pytest.mark.asyncio
    async def test_embed_many_returns_list(self):
        service, _ = _make_service()
        results = await service.embed_many([
            EmbeddingInput(text="Complaint A pothole road."),
            EmbeddingInput(text="Complaint B garbage bins."),
        ])
        assert isinstance(results, list)
        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_embed_many_all_success(self):
        service, _ = _make_service()
        results = await service.embed_many([
            EmbeddingInput(text="Pothole near CBIT."),
            EmbeddingInput(text="Flooding near Miyapur."),
            EmbeddingInput(text="Garbage not collected."),
        ])
        for r in results:
            assert isinstance(r, EmbeddingResult)

    @pytest.mark.asyncio
    async def test_embed_many_empty_batch(self):
        service, _ = _make_service()
        results = await service.embed_many([])
        assert results == []

    @pytest.mark.asyncio
    async def test_embed_many_partial_failure(self):
        """One item failing should not kill the rest."""
        service, _ = _make_service(api_failure=True)
        # All will fail with api_failure=True; partial means each fails independently
        results = await service.embed_many([
            EmbeddingInput(text="Complaint A."),
            EmbeddingInput(text="Complaint B."),
        ])
        assert len(results) == 2
        for r in results:
            assert isinstance(r, Exception)


# ===========================================================================
# CONFIG (Task 1)
# ===========================================================================
class TestConfig:

    def test_config_imports(self):
        from config.embedding import cfg
        assert cfg.EMBEDDING_MODEL == "gemini-embedding-001"
        assert cfg.EMBEDDING_DIMENSION == 3072
        assert cfg.SIMILARITY_THRESHOLD == 0.85
        assert cfg.LOCATION_RADIUS_METERS == 50.0

    def test_config_retry_defaults(self):
        from config.embedding import cfg
        assert cfg.MAX_RETRIES == 3
        assert cfg.INITIAL_BACKOFF == 1.0
        assert cfg.MAX_BACKOFF == 16.0
        assert cfg.JITTER_FACTOR == 0.20

    def test_config_cache_default(self):
        from config.embedding import cfg
        assert cfg.CACHE_SIZE == 1024

    def test_config_retryable_codes(self):
        from config.embedding import cfg
        assert "429" in cfg.RETRYABLE_HTTP_CODES
        assert "503" in cfg.RETRYABLE_HTTP_CODES

    def test_config_non_retryable_codes(self):
        from config.embedding import cfg
        assert "400" in cfg.NON_RETRYABLE_HTTP_CODES
        assert "401" in cfg.NON_RETRYABLE_HTTP_CODES
        assert "403" in cfg.NON_RETRYABLE_HTTP_CODES


# ===========================================================================
# METRICS COLLECTOR (Task 2)
# ===========================================================================
class TestMetricsCollector:

    def _fresh(self):
        from utils.embedding_metrics import EmbeddingMetricsCollector
        return EmbeddingMetricsCollector()

    def test_initial_summary_zeros(self):
        m = self._fresh()
        s = m.get_summary()
        assert s["total_calls"] == 0
        assert s["total_failures"] == 0
        assert s["cache"]["hits"] == 0

    def test_record_success_increments_calls(self):
        m = self._fresh()
        m.record_call(text_length=50, latency_ms=200, dimension=3072,
                      cached=False, retry_count=0, success=True)
        assert m.get_summary()["total_calls"] == 1
        assert m.get_summary()["total_failures"] == 0

    def test_record_failure_increments_failures(self):
        m = self._fresh()
        m.record_call(text_length=50, latency_ms=100, dimension=0,
                      cached=False, retry_count=1, success=False,
                      error_type="APIError")
        s = m.get_summary()
        assert s["total_failures"] == 1

    def test_cache_hit_tracked(self):
        m = self._fresh()
        m.record_call(text_length=50, latency_ms=0, dimension=3072,
                      cached=True, retry_count=0, success=True)
        assert m.get_summary()["cache"]["hits"] == 1
        assert m.get_summary()["cache"]["misses"] == 0

    def test_cache_miss_tracked(self):
        m = self._fresh()
        m.record_call(text_length=50, latency_ms=500, dimension=3072,
                      cached=False, retry_count=0, success=True)
        assert m.get_summary()["cache"]["misses"] == 1

    def test_latency_percentiles(self):
        m = self._fresh()
        # Record 10 calls with known latencies
        for i in range(1, 11):
            m.record_call(text_length=10, latency_ms=float(i * 100),
                          dimension=3072, cached=False, retry_count=0, success=True)
        s = m.get_summary()["latency_ms"]
        assert s["avg"] == 550.0     # average of 100..1000
        assert s["p50"] >= 500.0
        assert s["p95"] >= 900.0
        assert s["samples"] == 10

    def test_similarity_recording(self):
        m = self._fresh()
        m.record_similarity(score=0.95, is_duplicate=True, threshold=0.85)
        m.record_similarity(score=0.70, is_duplicate=False, threshold=0.85)
        s = m.get_summary()["similarity"]
        assert s["total_comparisons"] == 2
        assert s["duplicates_found"] == 1

    def test_reset_clears_all(self):
        m = self._fresh()
        m.record_call(text_length=50, latency_ms=200, dimension=3072,
                      cached=False, retry_count=0, success=True)
        m.reset()
        assert m.get_summary()["total_calls"] == 0


# ===========================================================================
# TEXT NORMALIZATION (Task 3 / 5)
# ===========================================================================
class TestTextNormalization:

    def test_normalize_strips_whitespace(self):
        from agents.embedding.gemini_provider import _normalize_text
        assert _normalize_text("  hello  ") == "hello"

    def test_normalize_collapses_spaces(self):
        from agents.embedding.gemini_provider import _normalize_text
        assert _normalize_text("a   b   c") == "a b c"

    def test_normalize_lowercase(self):
        from agents.embedding.gemini_provider import _normalize_text
        assert _normalize_text("Large Pothole") == "large pothole"

    def test_normalize_tabs_and_newlines(self):
        from agents.embedding.gemini_provider import _normalize_text
        assert _normalize_text("hello\t\nworld") == "hello world"

    def test_sha256_consistent(self):
        from agents.embedding.gemini_provider import _sha256
        assert _sha256("hello") == _sha256("hello")

    def test_sha256_different_inputs(self):
        from agents.embedding.gemini_provider import _sha256
        assert _sha256("hello") != _sha256("world")

    def test_lru_cache_stores_and_retrieves(self):
        from agents.embedding.gemini_provider import _LRUCache
        c = _LRUCache(capacity=2)
        c.put("k1", [0.1, 0.2])
        c.put("k2", [0.3, 0.4])
        assert c.get("k1") == [0.1, 0.2]
        assert c.get("k2") == [0.3, 0.4]

    def test_lru_cache_evicts_oldest(self):
        from agents.embedding.gemini_provider import _LRUCache
        c = _LRUCache(capacity=2)
        c.put("k1", [1.0])
        c.put("k2", [2.0])
        c.put("k3", [3.0])   # should evict k1
        assert c.get("k1") is None
        assert c.get("k2") is not None
        assert c.get("k3") is not None

    def test_lru_cache_miss_returns_none(self):
        from agents.embedding.gemini_provider import _LRUCache
        c = _LRUCache(capacity=10)
        assert c.get("nonexistent") is None

    def test_jitter_delay_within_bounds(self):
        from agents.embedding.gemini_provider import _jittered_delay
        import random
        random.seed(42)
        delay = _jittered_delay(attempt=1, initial=1.0, maximum=16.0, jitter=0.20)
        assert 0.8 <= delay <= 1.2  # 1.0 ± 20%

    def test_is_retryable_429(self):
        from agents.embedding.gemini_provider import _is_retryable
        from agents.embedding.exceptions import APIError
        exc = APIError(detail="HTTP 429 rate limit exceeded")
        assert _is_retryable(exc) is True

    def test_is_retryable_503(self):
        from agents.embedding.gemini_provider import _is_retryable
        from agents.embedding.exceptions import APIError
        exc = APIError(detail="503 service overload")
        assert _is_retryable(exc) is True

    def test_not_retryable_401(self):
        from agents.embedding.gemini_provider import _is_retryable
        from agents.embedding.exceptions import APIError
        exc = APIError(detail="401 unauthorized invalid api key")
        assert _is_retryable(exc) is False

    def test_not_retryable_403(self):
        from agents.embedding.gemini_provider import _is_retryable
        from agents.embedding.exceptions import APIError
        exc = APIError(detail="403 forbidden")
        assert _is_retryable(exc) is False

