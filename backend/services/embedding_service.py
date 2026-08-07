# =============================================================================
# services.embedding_service — Async Embedding Service
# =============================================================================
# Responsibilities:
#   1. Accept complaint text.
#   2. Validate input is non-empty.
#   3. Generate embedding via GeminiProvider (gemini-embedding-001).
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

from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from agents.embedding.exceptions import (
    APIError,
    DatabaseError,
    EmbeddingError,
    EmptyTextError,
    InvalidResponseError,
    TimeoutError,
)
from agents.embedding.provider import EmbeddingProvider
from agents.embedding.schemas import EmbeddingInput, EmbeddingResult
from models.embedding import Embedding, _PGVECTOR_AVAILABLE


class EmbeddingService:
    """
    Async service that generates and persists complaint embeddings.

    Dependencies are constructor-injected — the service is fully unit-testable
    with a mock provider and a mock AsyncSession.

    Usage (internal pipeline)::

        result = await embedding_service.embed(
            EmbeddingInput(
                text="Large pothole near CBIT Main Gate.",
                complaint_id=str(complaint.id),
            )
        )
        embedding_id = result.embedding_id   # store on complaint row

    Usage (via FastAPI DI)::

        @router.post("/embeddings")
        async def embed(
            body: EmbeddingInput,
            service: EmbeddingService = Depends(get_embedding_service),
        ):
            return await service.embed(body)
    """

    def __init__(
        self,
        provider: EmbeddingProvider,
        session: AsyncSession,
    ) -> None:
        self._provider = provider
        self._session = session
        logger.info(
            "[EmbeddingService] Initialised — provider={p}, dimension={dim}",
            p=self._provider.model_name,
            dim=self._provider.dimension,
        )

    # -----------------------------------------------------------------------
    # Public API
    # -----------------------------------------------------------------------

    async def embed(self, payload: EmbeddingInput) -> EmbeddingResult:
        """
        Generate and persist an embedding for the given complaint text.

        Steps:
            1. Reject empty/whitespace input.
            2. Call GeminiProvider.encode() → list[float] of length 3072.
            3. Persist Embedding row to PostgreSQL.
            4. Return EmbeddingResult.

        Args:
            payload: EmbeddingInput (text, optional complaint_id).

        Returns:
            EmbeddingResult(embedding_id, dimension=3072, embedding=[...]).

        Raises:
            EmptyTextError:       text is empty or whitespace-only (400).
            APIError:             Gemini API call failed (502).
            TimeoutError:         Gemini API timed out (504).
            InvalidResponseError: Gemini returned a malformed response (502).
            DatabaseError:        PostgreSQL insert failed (500).
        """
        # --- Step 1: Validate ---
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
        except (APIError, TimeoutError, InvalidResponseError):
            raise  # domain exceptions — let caller map to HTTP
        except Exception as exc:
            logger.error(
                "[EmbeddingService] Unexpected provider error: {err}", err=str(exc)
            )
            raise APIError(detail=str(exc)) from exc

        dimension = len(vector)
        logger.debug(
            "[EmbeddingService] Vector generated — dim={dim}", dim=dimension
        )

        # --- Step 3: Persist ---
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

        # --- Step 4: Return ---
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

        If pgvector is not installed, the vector is JSON-serialised (Text fallback).

        Raises:
            DatabaseError: On SQLAlchemyError during commit.
        """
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
# Dependency providers (FastAPI DI)
# ---------------------------------------------------------------------------

def get_embedding_service(session: AsyncSession) -> EmbeddingService:
    """
    FastAPI dependency — returns a configured EmbeddingService.

    Wire into a router like::

        from utils.dependencies import get_db

        @router.post("/embeddings")
        async def embed(
            body: EmbeddingInput,
            service: EmbeddingService = Depends(
                lambda session=Depends(get_db): get_embedding_service(session)
            ),
        ):
            ...

    The GeminiProvider is a process-level singleton — no model loading,
    just one configured client per worker.
    """
    provider = _get_or_create_provider()
    return EmbeddingService(provider=provider, session=session)


# Process-level singleton — one GeminiProvider per worker process
_provider_singleton: EmbeddingProvider | None = None


def _get_or_create_provider() -> EmbeddingProvider:
    """Return the singleton GeminiProvider, creating it on first call."""
    global _provider_singleton
    if _provider_singleton is None:
        from agents.embedding.gemini_provider import GeminiProvider
        from config import get_settings
        settings = get_settings()
        _provider_singleton = GeminiProvider(
            api_key=settings.gemini_api_key,
            timeout=settings.embedding_api_timeout,
            model=settings.embedding_model_name,
        )
    return _provider_singleton
