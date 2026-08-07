# =============================================================================
# services.embedding_service — Async Embedding Service
# =============================================================================
# Responsibilities:
#   1. Accept complaint text.
#   2. Validate input.
#   3. Generate embedding via EmbeddingProvider (BGE-M3).
#   4. Persist the embedding record to PostgreSQL (pgvector).
#   5. Return embedding_id, dimension, and the vector.
#
# What this service does NOT do:
#   - Cosine similarity search
#   - Nearest-neighbour lookup
#   - Duplicate detection
#   - Incident creation
# =============================================================================

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from agents.embedding.exceptions import (
    DatabaseError,
    EmptyTextError,
    EmbeddingError,
    InferenceError,
    ModelLoadError,
)
from agents.embedding.provider import EmbeddingProvider
from agents.embedding.schemas import EmbeddingInput, EmbeddingResult
from models.embedding import Embedding, _PGVECTOR_AVAILABLE


class EmbeddingService:
    """
    Async service that generates and persists complaint embeddings.

    Dependencies are injected via the constructor — the service is fully
    unit-testable with mock providers and a mock session.

    Usage (via FastAPI DI)::

        @router.post("/embeddings")
        async def embed(
            body: EmbeddingInput,
            service: EmbeddingService = Depends(get_embedding_service),
        ):
            return await service.embed(body)

    Usage (in pipeline orchestrator)::

        result = await embedding_service.embed(
            EmbeddingInput(
                text="Large pothole near CBIT Main Gate.",
                complaint_id=str(complaint.id),
            )
        )
        # result.embedding_id can now be stored on the complaint record
    """

    def __init__(
        self,
        provider: EmbeddingProvider,
        session: AsyncSession,
    ) -> None:
        self._provider = provider
        self._session = session
        logger.info(
            "[EmbeddingService] Initialised — provider={p}",
            p=self._provider.model_name,
        )

    # -----------------------------------------------------------------------
    # Public API
    # -----------------------------------------------------------------------

    async def embed(self, payload: EmbeddingInput) -> EmbeddingResult:
        """
        Generate and persist an embedding for the given text.

        Steps:
            1. Validate text is non-empty.
            2. Call EmbeddingProvider.encode() → list[float].
            3. Persist Embedding row to PostgreSQL.
            4. Return EmbeddingResult(embedding_id, dimension, embedding).

        Args:
            payload: EmbeddingInput with text and optional complaint_id.

        Returns:
            EmbeddingResult with the persisted record's UUID, dimension, and vector.

        Raises:
            EmptyTextError:  If text is empty or whitespace-only (400).
            ModelLoadError:  If the BGE-M3 model cannot be loaded (503).
            InferenceError:  If encoding fails (500).
            DatabaseError:   If the DB insert fails (500).
        """
        # --- Step 1: Validate input ---
        if not payload.text or not payload.text.strip():
            logger.warning("[EmbeddingService] Rejected empty text")
            raise EmptyTextError()

        logger.info(
            "[EmbeddingService] Embedding — chars={chars}, complaint_id={cid}",
            chars=len(payload.text),
            cid=payload.complaint_id or "none",
        )

        # --- Step 2: Generate embedding ---
        try:
            vector: list[float] = await self._provider.encode(payload.text)
        except (ModelLoadError, InferenceError):
            raise  # already typed — let the endpoint handler map to HTTP
        except Exception as exc:
            logger.error(
                "[EmbeddingService] Unexpected encode error: {err}", err=str(exc)
            )
            raise InferenceError(detail=str(exc)) from exc

        dimension = len(vector)
        logger.debug(
            "[EmbeddingService] Vector generated — dim={dim}", dim=dimension
        )

        # --- Step 3: Persist to DB ---
        embedding_id = await self._persist(
            text=payload.text,
            complaint_id=payload.complaint_id,
            vector=vector,
            dimension=dimension,
        )

        logger.info(
            "[EmbeddingService] Stored — embedding_id={eid}, dim={dim}",
            eid=embedding_id,
            dim=dimension,
        )

        # --- Step 4: Return result ---
        return EmbeddingResult(
            embedding_id=embedding_id,
            dimension=dimension,
            embedding=vector,
        )

    # -----------------------------------------------------------------------
    # Private helpers
    # -----------------------------------------------------------------------

    async def _persist(
        self,
        text: str,
        complaint_id: str | None,
        vector: list[float],
        dimension: int,
    ) -> str:
        """
        Insert an Embedding record and return its UUID string.

        If pgvector is not installed, the vector is serialised as a JSON string
        (fallback for development without PostgreSQL + pgvector).

        Raises:
            DatabaseError: If the SQLAlchemy session commit fails.
        """
        # Serialise vector for non-pgvector fallback
        vector_value = vector if _PGVECTOR_AVAILABLE else json.dumps(vector)

        record = Embedding(
            complaint_id=complaint_id,
            model_name=self._provider.model_name,
            dimension=dimension,
            source_text=text,
            vector=vector_value,
        )

        try:
            self._session.add(record)
            await self._session.commit()
            await self._session.refresh(record)
        except SQLAlchemyError as exc:
            await self._session.rollback()
            logger.error(
                "[EmbeddingService] DB persist failed: {err}", err=str(exc)
            )
            raise DatabaseError(detail=str(exc)) from exc

        return str(record.id)


# ---------------------------------------------------------------------------
# Dependency providers (for FastAPI DI)
# ---------------------------------------------------------------------------

def get_embedding_service(session: AsyncSession) -> EmbeddingService:
    """
    FastAPI dependency that returns a configured EmbeddingService.

    Wire into an endpoint like::

        from utils.dependencies import get_db

        @router.post("/embeddings")
        async def embed(
            body: EmbeddingInput,
            service: EmbeddingService = Depends(
                lambda session=Depends(get_db): get_embedding_service(session)
            ),
        ):
            ...

    The BGEProvider is a process-level singleton — model load happens once.
    """
    from agents.embedding.bge_provider import BGEProvider
    from config import get_settings

    settings = get_settings()
    provider = _get_or_create_provider(settings.embedding_model_name)
    return EmbeddingService(provider=provider, session=session)


# Process-level provider singleton — model loaded once per worker
_provider_singleton: EmbeddingProvider | None = None


def _get_or_create_provider(model_name: str) -> EmbeddingProvider:
    """Return the singleton BGEProvider, creating it on first call."""
    global _provider_singleton
    if _provider_singleton is None:
        from agents.embedding.bge_provider import BGEProvider
        _provider_singleton = BGEProvider(model_name=model_name)
    return _provider_singleton
