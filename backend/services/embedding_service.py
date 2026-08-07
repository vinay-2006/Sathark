# =============================================================================
# services.embedding_service — Async Embedding Service
# =============================================================================
# Responsibilities:
#   1. Accept complaint text (single or batch).
#   2. Validate input.
#   3. Generate embedding via GeminiProvider (gemini-embedding-001).
#   4. Record call metrics (latency, cache hit, retry count).
#   5. Persist the embedding record to PostgreSQL (pgvector).
#   6. Return EmbeddingResult (with optional EmbeddingMetadata).
#
# What this service does NOT do:
#   - Cosine similarity search
#   - Nearest-neighbour lookup
#   - Duplicate detection
#   - Incident creation
# =============================================================================

from __future__ import annotations

import json
import time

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
from agents.embedding.schemas import (
    EmbeddingInput,
    EmbeddingMetadata,
    EmbeddingResult,
)
from config.embedding import cfg
from models.embedding import Embedding, _PGVECTOR_AVAILABLE
from utils.embedding_metrics import metrics as emb_metrics


class EmbeddingService:
    """
    Async service that generates and persists complaint embeddings.

    Dependencies are constructor-injected — fully unit-testable with
    mock provider and mock AsyncSession.

    Usage (internal pipeline)::

        result = await service.embed(
            EmbeddingInput(text="Large pothole near CBIT Main Gate.",
                           complaint_id=str(complaint.id))
        )
        embedding_id   = result.embedding_id
        metadata       = result.metadata   # latency, cached, retry_count, ...

    Usage (batch)::

        results = await service.embed_many([
            EmbeddingInput(text="Complaint A"),
            EmbeddingInput(text="Complaint B"),
        ])
    """

    def __init__(
        self,
        provider: EmbeddingProvider,
        session: AsyncSession,
    ) -> None:
        self._provider = provider
        self._session  = session
        logger.info(
            "[EmbeddingService] Initialised — provider={p}, dimension={dim}",
            p=self._provider.model_name,
            dim=self._provider.dimension,
        )

    # -----------------------------------------------------------------------
    # Public API — single embed
    # -----------------------------------------------------------------------

    async def embed(self, payload: EmbeddingInput) -> EmbeddingResult:
        """
        Generate and persist an embedding for the given complaint text.

        Steps:
            1. Reject empty/whitespace input.
            2. Call GeminiProvider.encode_with_meta() → (vector, metadata).
            3. Record call in EmbeddingMetricsCollector.
            4. Persist Embedding row to PostgreSQL.
            5. Return EmbeddingResult with populated metadata.

        Args:
            payload: EmbeddingInput (text, optional complaint_id).

        Returns:
            EmbeddingResult(embedding_id, dimension, embedding, metadata).

        Raises:
            EmptyTextError:       Text empty/whitespace (400).
            APIError:             Gemini API failure (502).
            TimeoutError:         Gemini timed out (504).
            InvalidResponseError: Malformed Gemini response (502).
            DatabaseError:        PostgreSQL insert failed (500).
        """
        if not payload.text or not payload.text.strip():
            logger.warning("[EmbeddingService] Rejected empty text")
            raise EmptyTextError()

        logger.info(
            "[EmbeddingService] Embedding — chars={chars}, complaint_id={cid}",
            chars=len(payload.text),
            cid=payload.complaint_id or "none",
        )

        # --- Generate embedding (with metadata) ---
        t0 = time.perf_counter()
        error_type: str | None = None
        vector: list[float]
        meta: EmbeddingMetadata

        try:
            # Use encode_with_meta if provider supports it, fallback to encode
            if hasattr(self._provider, "encode_with_meta"):
                vector, meta = await self._provider.encode_with_meta(payload.text)
            else:
                vector = await self._provider.encode(payload.text)
                latency_ms = (time.perf_counter() - t0) * 1000
                meta = EmbeddingMetadata.build(
                    dimension=len(vector),
                    latency_ms=latency_ms,
                    cached=False,
                    retry_count=0,
                    model=self._provider.model_name,
                )

        except (APIError, TimeoutError, InvalidResponseError, EmptyTextError) as exc:
            error_type = type(exc).__name__
            elapsed_ms = (time.perf_counter() - t0) * 1000
            emb_metrics.record_call(
                text_length=len(payload.text),
                latency_ms=elapsed_ms,
                dimension=0,
                cached=False,
                retry_count=0,
                success=False,
                error_type=error_type,
            )
            emb_metrics.record_api_failure(error_type, detail=str(exc))
            raise

        except Exception as exc:
            error_type = type(exc).__name__
            elapsed_ms = (time.perf_counter() - t0) * 1000
            emb_metrics.record_call(
                text_length=len(payload.text),
                latency_ms=elapsed_ms,
                dimension=0,
                cached=False,
                retry_count=0,
                success=False,
                error_type=error_type,
            )
            raise APIError(detail=str(exc)) from exc

        # --- Record success metrics ---
        emb_metrics.record_call(
            text_length=len(payload.text),
            latency_ms=meta.latency_ms,
            dimension=meta.dimension,
            cached=meta.cached,
            retry_count=meta.retry_count,
            success=True,
        )

        # --- Persist to DB ---
        embedding_id = await self._persist(
            text=payload.text,
            complaint_id=payload.complaint_id,
            vector=vector,
            dimension=meta.dimension,
        )

        logger.info(
            "[EmbeddingService] Stored — embedding_id={eid}, dim={dim}, "
            "cached={c}, latency={l:.1f}ms, retries={r}",
            eid=embedding_id,
            dim=meta.dimension,
            c=meta.cached,
            l=meta.latency_ms,
            r=meta.retry_count,
        )

        return EmbeddingResult(
            embedding_id=embedding_id,
            dimension=meta.dimension,
            embedding=vector,
            metadata=meta,
        )

    # -----------------------------------------------------------------------
    # Public API — batch embed (Task 6)
    # -----------------------------------------------------------------------

    async def embed_many(
        self, payloads: list[EmbeddingInput]
    ) -> list[EmbeddingResult | Exception]:
        """
        Embed a batch of complaints with partial-failure semantics.

        Each element in the returned list is either an EmbeddingResult
        (success) or an Exception (failure for that item). Order preserved.

        Concurrency is managed inside GeminiProvider.encode_many() via
        asyncio.Semaphore(cfg.BATCH_CONCURRENCY).

        Args:
            payloads: List of EmbeddingInput payloads.

        Returns:
            List of EmbeddingResult | Exception, same length as payloads.
        """
        if not payloads:
            return []

        texts = [p.text for p in payloads]

        # Delegate batch encoding to provider
        raw_results = await self._provider.encode_many(texts)

        # Persist successes and construct results
        output: list[EmbeddingResult | Exception] = []
        for payload, raw in zip(payloads, raw_results):
            if isinstance(raw, Exception):
                output.append(raw)
                continue
            try:
                vector = raw
                dimension = len(vector)
                embedding_id = await self._persist(
                    text=payload.text,
                    complaint_id=payload.complaint_id,
                    vector=vector,
                    dimension=dimension,
                )
                output.append(
                    EmbeddingResult(
                        embedding_id=embedding_id,
                        dimension=dimension,
                        embedding=vector,
                        metadata=None,  # metadata not tracked per-item in batch
                    )
                )
            except Exception as exc:
                output.append(exc)

        successes = sum(1 for r in output if not isinstance(r, Exception))
        logger.info(
            "[EmbeddingService] embed_many complete — total={t}, ok={ok}, fail={f}",
            t=len(payloads),
            ok=successes,
            f=len(payloads) - successes,
        )
        return output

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

        Falls back to JSON Text if pgvector is not installed.

        Raises:
            DatabaseError: On SQLAlchemy commit failure.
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
# FastAPI Dependency providers
# ---------------------------------------------------------------------------

def get_embedding_service(session: AsyncSession) -> EmbeddingService:
    """
    FastAPI dependency — returns a configured EmbeddingService.

    The GeminiProvider is a process-level singleton (model=cfg.EMBEDDING_MODEL,
    timeout=cfg.API_TIMEOUT, retries=cfg.MAX_RETRIES, cache=cfg.CACHE_SIZE).
    """
    provider = _get_or_create_provider()
    return EmbeddingService(provider=provider, session=session)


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
        )
    return _provider_singleton
