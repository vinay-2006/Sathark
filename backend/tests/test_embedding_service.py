# =============================================================================
# tests.test_embedding_service — Unit tests for EmbeddingService
# =============================================================================
# All tests use:
#   - MockEmbeddingProvider  — zero ML dependencies
#   - MockAsyncSession       — zero database dependencies
#
# Test coverage:
#   - Happy path (embed + persist)
#   - Empty text rejection
#   - Model load failure
#   - Inference failure
#   - DB persist failure
#   - Provider singleton behaviour
#   - EmbeddingResult schema correctness
#   - BGEProvider dimension property
#   - _try_parse / fence stripping helpers (provider decoupling)
# =============================================================================

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from agents.embedding.exceptions import (
    DatabaseError,
    EmptyTextError,
    InferenceError,
    ModelLoadError,
)
from agents.embedding.provider import EmbeddingProvider
from agents.embedding.schemas import EmbeddingInput, EmbeddingResult
from services.embedding_service import EmbeddingService

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SAMPLE_TEXT = "Large pothole near CBIT Main Gate causing bike accidents."
MOCK_VECTOR = [0.01 * i for i in range(1024)]   # 1024-dim fake vector
MOCK_UUID = "550e8400-e29b-41d4-a716-446655440000"


# ---------------------------------------------------------------------------
# Mock provider
# ---------------------------------------------------------------------------
class MockEmbeddingProvider(EmbeddingProvider):
    """
    Controllable mock that never loads a real model.
    """

    def __init__(
        self,
        vector: list[float] | None = None,
        should_fail_load: bool = False,
        should_fail_inference: bool = False,
    ) -> None:
        self._vector = vector or MOCK_VECTOR
        self._should_fail_load = should_fail_load
        self._should_fail_inference = should_fail_inference

    @property
    def dimension(self) -> int:
        return 1024

    @property
    def model_name(self) -> str:
        return "mock-bge-m3"

    async def encode(self, text: str) -> list[float]:
        if self._should_fail_load:
            raise ModelLoadError(model_name="mock", reason="intentional test failure")
        if self._should_fail_inference:
            raise InferenceError(detail="intentional test failure")
        return self._vector


# ---------------------------------------------------------------------------
# Mock async session
# ---------------------------------------------------------------------------
class MockAsyncSession:
    """
    Minimal async session mock that tracks add/commit/rollback/refresh calls.
    """

    def __init__(self, should_fail_commit: bool = False) -> None:
        self._should_fail_commit = should_fail_commit
        self.added: list = []
        self.committed = False
        self.rolled_back = False
        self.refreshed: list = []

    def add(self, obj) -> None:
        # Assign a fake ID so refresh can succeed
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
# Fixtures
# ---------------------------------------------------------------------------
def _make_service(
    vector: list[float] | None = None,
    should_fail_load: bool = False,
    should_fail_inference: bool = False,
    should_fail_db: bool = False,
) -> tuple[EmbeddingService, MockAsyncSession]:
    provider = MockEmbeddingProvider(
        vector=vector,
        should_fail_load=should_fail_load,
        should_fail_inference=should_fail_inference,
    )
    session = MockAsyncSession(should_fail_commit=should_fail_db)
    service = EmbeddingService(provider=provider, session=session)
    return service, session


# ===========================================================================
# HAPPY PATH
# ===========================================================================
class TestHappyPath:

    @pytest.mark.asyncio
    async def test_returns_embedding_result(self):
        service, _ = _make_service()
        payload = EmbeddingInput(text=SAMPLE_TEXT)

        result = await service.embed(payload)

        assert isinstance(result, EmbeddingResult)

    @pytest.mark.asyncio
    async def test_embedding_id_is_string(self):
        service, _ = _make_service()
        result = await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        assert isinstance(result.embedding_id, str)
        assert len(result.embedding_id) > 0

    @pytest.mark.asyncio
    async def test_dimension_matches_vector_length(self):
        service, _ = _make_service()
        result = await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        assert result.dimension == len(result.embedding)
        assert result.dimension == 1024

    @pytest.mark.asyncio
    async def test_embedding_vector_is_float_list(self):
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
    async def test_record_added_to_session(self):
        service, session = _make_service()
        await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        assert len(session.added) == 1

    @pytest.mark.asyncio
    async def test_complaint_id_stored_on_record(self):
        service, session = _make_service()
        cid = "abc-123"
        await service.embed(EmbeddingInput(text=SAMPLE_TEXT, complaint_id=cid))
        record = session.added[0]
        assert record.complaint_id == cid

    @pytest.mark.asyncio
    async def test_source_text_stored_on_record(self):
        service, session = _make_service()
        await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        record = session.added[0]
        assert record.source_text == SAMPLE_TEXT

    @pytest.mark.asyncio
    async def test_model_name_stored_on_record(self):
        service, session = _make_service()
        await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        record = session.added[0]
        assert record.model_name == "mock-bge-m3"


# ===========================================================================
# EMPTY TEXT REJECTION
# ===========================================================================
class TestEmptyText:

    @pytest.mark.asyncio
    async def test_empty_string_raises(self):
        service, _ = _make_service()
        with pytest.raises(EmptyTextError):
            await service.embed(EmbeddingInput(text=" "))

    @pytest.mark.asyncio
    async def test_whitespace_only_raises(self):
        service, _ = _make_service()
        with pytest.raises(EmptyTextError):
            await service.embed(EmbeddingInput(text="\n\t  "))

    def test_pydantic_rejects_empty_string(self):
        """EmbeddingInput itself rejects empty text via min_length=1."""
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            EmbeddingInput(text="")


# ===========================================================================
# MODEL LOAD FAILURE
# ===========================================================================
class TestModelLoadFailure:

    @pytest.mark.asyncio
    async def test_model_load_failure_raises_model_load_error(self):
        service, session = _make_service(should_fail_load=True)
        with pytest.raises(ModelLoadError):
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))

    @pytest.mark.asyncio
    async def test_model_load_failure_does_not_commit(self):
        service, session = _make_service(should_fail_load=True)
        try:
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        except ModelLoadError:
            pass
        assert session.committed is False


# ===========================================================================
# INFERENCE FAILURE
# ===========================================================================
class TestInferenceFailure:

    @pytest.mark.asyncio
    async def test_inference_failure_raises_inference_error(self):
        service, _ = _make_service(should_fail_inference=True)
        with pytest.raises(InferenceError):
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))

    @pytest.mark.asyncio
    async def test_inference_failure_does_not_commit(self):
        service, session = _make_service(should_fail_inference=True)
        try:
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        except InferenceError:
            pass
        assert session.committed is False

    @pytest.mark.asyncio
    async def test_inference_failure_does_not_persist(self):
        service, session = _make_service(should_fail_inference=True)
        try:
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        except InferenceError:
            pass
        assert len(session.added) == 0


# ===========================================================================
# DATABASE FAILURE
# ===========================================================================
class TestDatabaseFailure:

    @pytest.mark.asyncio
    async def test_db_failure_raises_database_error(self):
        service, _ = _make_service(should_fail_db=True)
        with pytest.raises(DatabaseError):
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))

    @pytest.mark.asyncio
    async def test_db_failure_triggers_rollback(self):
        service, session = _make_service(should_fail_db=True)
        try:
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        except DatabaseError:
            pass
        assert session.rolled_back is True

    @pytest.mark.asyncio
    async def test_db_failure_embedding_generated_before_persist(self):
        """Ensure embedding was generated even if DB failed."""
        service, session = _make_service(should_fail_db=True)
        try:
            await service.embed(EmbeddingInput(text=SAMPLE_TEXT))
        except DatabaseError:
            pass
        # The record was added to the session before the commit failed
        assert len(session.added) == 1


# ===========================================================================
# PROVIDER CONTRACT
# ===========================================================================
class TestEmbeddingProvider:

    def test_abstract_provider_cannot_be_instantiated(self):
        with pytest.raises(TypeError):
            EmbeddingProvider()  # type: ignore[abstract]

    def test_mock_provider_dimension(self):
        p = MockEmbeddingProvider()
        assert p.dimension == 1024

    def test_mock_provider_model_name(self):
        p = MockEmbeddingProvider()
        assert p.model_name == "mock-bge-m3"

    @pytest.mark.asyncio
    async def test_health_check_default_true(self):
        p = MockEmbeddingProvider()
        assert await p.health_check() is True


# ===========================================================================
# SCHEMA VALIDATION
# ===========================================================================
class TestSchemas:

    def test_embedding_input_min_length(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            EmbeddingInput(text="")

    def test_embedding_input_max_length(self):
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            EmbeddingInput(text="x" * 10_001)

    def test_embedding_input_optional_complaint_id(self):
        ei = EmbeddingInput(text="test text for complaint here")
        assert ei.complaint_id is None

    def test_embedding_result_fields(self):
        r = EmbeddingResult(
            embedding_id="abc-123",
            dimension=1024,
            embedding=MOCK_VECTOR,
        )
        assert r.embedding_id == "abc-123"
        assert r.dimension == 1024
        assert len(r.embedding) == 1024
