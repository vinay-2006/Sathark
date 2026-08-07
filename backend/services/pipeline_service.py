# =============================================================================
# services.pipeline_service — Full AI Pipeline Orchestrator
# =============================================================================
# Coordinates the end-to-end complaint processing pipeline:
#
#   1. SpeechService.process_audio(file)        → transcript + translation
#   2. NLPAgent.triage(english_translation)      → structured triage JSON
#   3. EmbeddingService.embed(english_translation) → embedding vector
#   4. DuplicateService.check(description, category, lat, lng)
#                                                → duplicate decision
#
# Returns a combined PipelineResponse with both duplicate status and
# the structured triage output (including the embedding vector).
#
# What this service does NOT do:
#   - Incident creation or DB insert/update
#   - NLP implementation (uses NLPAgent)
#   - Speech implementation (uses SpeechService)
#   - Embedding generation (uses EmbeddingService)
#   - Duplicate algorithm (uses DuplicateService)
# =============================================================================

from __future__ import annotations

import time
from typing import TYPE_CHECKING

from loguru import logger

from agents.duplicate.schemas import DuplicateCheckRequest
from agents.embedding.schemas import EmbeddingInput
from agents.nlp.schemas import TriageOutput

if TYPE_CHECKING:
    from agents.duplicate.service import DuplicateService
    from agents.nlp.agent import NLPAgent
    from services.embedding_service import EmbeddingService
    from services.speech_service import SpeechService


class PipelineError(Exception):
    """Raised when a pipeline stage fails."""

    def __init__(self, stage: str, detail: str, status_code: int = 500):
        self.stage = stage
        self.detail = detail
        self.status_code = status_code
        super().__init__(f"Pipeline failed at stage '{stage}': {detail}")


class PipelineService:
    """
    Orchestrates the full AI processing pipeline for a complaint.

    Architecture::

        POST /pipeline (multipart/form-data)
              │
              ├─ file (audio)
              ├─ category
              ├─ latitude
              └─ longitude
              │
              ▼
        ┌──────────────┐
        │ SpeechService │  → transcript + english_translation
        └──────┬───────┘
               ▼
        ┌──────────────┐
        │   NLPAgent    │  → severity, entities, landmarks, keywords, summary
        └──────┬───────┘
               ▼
        ┌──────────────┐
        │ Embedding     │  → 3072-dim vector
        │ Service       │
        └──────┬───────┘
               ▼
        ┌──────────────┐
        │ Duplicate     │  → incident_exists, incident_id, similarity
        │ Service       │
        └──────┬───────┘
               ▼
        PipelineResponse

    All four services are constructor-injected for testability.
    """

    def __init__(
        self,
        speech_service: SpeechService,
        nlp_agent: NLPAgent,
        embedding_service: EmbeddingService,
        duplicate_service: DuplicateService,
    ) -> None:
        self._speech = speech_service
        self._nlp = nlp_agent
        self._embedding = embedding_service
        self._duplicate = duplicate_service
        logger.info("[PipelineService] Initialised with all 4 stages")

    async def run(
        self,
        *,
        audio_data: bytes,
        filename: str,
        content_type: str,
        category: str,
        latitude: float,
        longitude: float,
    ) -> dict:
        """
        Execute the full four-stage pipeline.

        Args:
            audio_data:   Raw audio file bytes.
            filename:     Original filename.
            content_type: MIME type of the audio file.
            category:     Complaint category (Road, Garbage, etc.).
            latitude:     WGS-84 latitude.
            longitude:    WGS-84 longitude.

        Returns:
            Combined pipeline result dict::

                {
                    "incident_exists": true/false,
                    "incident_id": "INC-xxx" | null,
                    "structured_json": {
                        "severity": "...",
                        "entities": [...],
                        "landmarks": [...],
                        "keywords": [...],
                        "summary": "...",
                        "embedding": [...]
                    }
                }

        Raises:
            PipelineError: If any stage fails.
        """
        pipeline_start = time.monotonic()
        logger.info(
            "[PipelineService] Starting — file={f}, category={c}, "
            "lat={lat}, lng={lng}",
            f=filename,
            c=category,
            lat=latitude,
            lng=longitude,
        )

        # ─── Stage 1: Speech → Transcript ───────────────────────────────
        try:
            speech_result = await self._speech.process_audio(
                audio_data=audio_data,
                filename=filename,
                content_type=content_type,
            )
            english_text = speech_result.english_translation
            logger.info(
                "[PipelineService] Stage 1 (Speech) complete — "
                "lang={lang}, chars={c}",
                lang=speech_result.detected_language,
                c=len(english_text),
            )
        except Exception as exc:
            logger.error("[PipelineService] Stage 1 (Speech) failed: {e}", e=str(exc)[:200])
            raise PipelineError(
                stage="speech",
                detail=str(exc),
                status_code=getattr(exc, "status_code", 502),
            ) from exc

        # ─── Stage 2: Triage (NLP) ──────────────────────────────────────
        try:
            triage_result: TriageOutput = await self._nlp.triage(
                description=english_text,
                category=category,
            )
            logger.info(
                "[PipelineService] Stage 2 (Triage) complete — "
                "severity={sev}, entities={ent}, keywords={kw}",
                sev=triage_result.severity,
                ent=len(triage_result.entities),
                kw=len(triage_result.keywords),
            )
        except Exception as exc:
            logger.error("[PipelineService] Stage 2 (Triage) failed: {e}", e=str(exc)[:200])
            raise PipelineError(
                stage="triage",
                detail=str(exc),
                status_code=getattr(exc, "status_code", 502),
            ) from exc

        # ─── Stage 3: Embedding ─────────────────────────────────────────
        try:
            embed_result = await self._embedding.embed(
                EmbeddingInput(text=english_text),
            )
            embedding_vector = embed_result.embedding
            logger.info(
                "[PipelineService] Stage 3 (Embedding) complete — "
                "dim={dim}, id={eid}",
                dim=len(embedding_vector),
                eid=embed_result.embedding_id,
            )
        except Exception as exc:
            logger.error("[PipelineService] Stage 3 (Embedding) failed: {e}", e=str(exc)[:200])
            raise PipelineError(
                stage="embedding",
                detail=str(exc),
                status_code=getattr(exc, "status_code", 502),
            ) from exc

        # ─── Stage 4: Duplicate Detection ───────────────────────────────
        try:
            dup_request = DuplicateCheckRequest(
                description=english_text,
                category=category,
                latitude=latitude,
                longitude=longitude,
            )
            dup_result = await self._duplicate.check(dup_request)
            logger.info(
                "[PipelineService] Stage 4 (Duplicate) complete — "
                "exists={ex}, id={iid}, sim={sim}",
                ex=dup_result.incident_exists,
                iid=dup_result.incident_id,
                sim=dup_result.similarity,
            )
        except Exception as exc:
            logger.error("[PipelineService] Stage 4 (Duplicate) failed: {e}", e=str(exc)[:200])
            raise PipelineError(
                stage="duplicate",
                detail=str(exc),
                status_code=getattr(exc, "status_code", 500),
            ) from exc

        # ─── Assemble Response ──────────────────────────────────────────
        elapsed = time.monotonic() - pipeline_start
        logger.info(
            "[PipelineService] Pipeline complete — elapsed={t:.2f}s",
            t=elapsed,
        )

        return {
            "incident_exists": dup_result.incident_exists,
            "incident_id": dup_result.incident_id,
            "structured_json": {
                "severity": triage_result.severity,
                "entities": triage_result.entities,
                "landmarks": triage_result.landmarks,
                "keywords": triage_result.keywords,
                "summary": triage_result.summary,
                "embedding": embedding_vector,
            },
        }
