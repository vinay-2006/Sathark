# =============================================================================
# services.pipeline_service — Full AI Pipeline Orchestrator (Unified)
# =============================================================================
# Coordinates the end-to-end complaint processing pipeline (7 stages):
#
#   1. SpeechService          → transcript + translation
#   2. NLPAgent.triage()      → structured triage JSON
#   3. EmbeddingService.embed → 3072-dim vector
#   4. DuplicateService.check → duplicate decision
#   5. CVService.predict      → visual severity (if image + supported category)
#   6. IncidentService        → create or merge incident + priority calculation
#   7. SummarizationAgent     → officer-ready summary
#
# Returns a combined PipelineResponse with the full processing result.
#
# Design decisions:
#   - Stages 5, 6, 7 are optional and degrade gracefully:
#     - CV: skipped if no image or unsupported category
#     - Incident: skipped if no DB session
#     - Summarization: skipped on error, falls back to triage summary
#   - Original 4-stage pipeline is fully preserved and backwards-compatible
# =============================================================================

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Optional

from loguru import logger

from agents.duplicate.schemas import DuplicateCheckRequest
from agents.embedding.schemas import EmbeddingInput
from agents.nlp.schemas import TriageOutput

if TYPE_CHECKING:
    from agents.duplicate.service import DuplicateService
    from agents.nlp.agent import NLPAgent
    from services.cv_service import CVService
    from services.embedding_service import EmbeddingService
    from services.incident_service import IncidentService
    from services.speech_service import SpeechService
    from sqlalchemy.ext.asyncio import AsyncSession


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
              ├─ image (optional)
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
        ┌──────────────┐
        │  CV Service   │  → visual_severity (optional, image-based)
        └──────┬───────┘
               ▼
        ┌──────────────┐
        │  Incident +   │  → create/merge incident, calculate priority
        │  Priority     │
        └──────┬───────┘
               ▼
        ┌──────────────┐
        │ Summarization │  → officer-ready final summary
        └──────┬───────┘
               ▼
        PipelineResponse

    All services are constructor-injected for testability.
    """

    def __init__(
        self,
        speech_service: SpeechService,
        nlp_agent: NLPAgent,
        embedding_service: EmbeddingService,
        duplicate_service: DuplicateService,
        cv_service: Optional[CVService] = None,
        incident_service: Optional[IncidentService] = None,
        db: Optional[AsyncSession] = None,
    ) -> None:
        self._speech = speech_service
        self._nlp = nlp_agent
        self._embedding = embedding_service
        self._duplicate = duplicate_service
        self._cv = cv_service
        self._incident = incident_service
        self._db = db
        stage_count = 4 + (1 if cv_service else 0) + (1 if incident_service else 0)
        logger.info("[PipelineService] Initialised with {n} stages", n=stage_count)

    async def run(
        self,
        *,
        audio_data: bytes,
        filename: str,
        content_type: str,
        category: str,
        latitude: float,
        longitude: float,
        image_path: Optional[str] = None,
    ) -> dict:
        """
        Execute the full pipeline.

        Args:
            audio_data:   Raw audio file bytes.
            filename:     Original filename.
            content_type: MIME type of the audio file.
            category:     Complaint category (Road, Garbage, etc.).
            latitude:     WGS-84 latitude.
            longitude:    WGS-84 longitude.
            image_path:   Optional path to complaint image for CV analysis.

        Returns:
            Combined pipeline result dict.

        Raises:
            PipelineError: If any critical stage fails.
        """
        pipeline_start = time.monotonic()
        logger.info(
            "[PipelineService] Starting — file={f}, category={c}, "
            "lat={lat}, lng={lng}, has_image={img}",
            f=filename,
            c=category,
            lat=latitude,
            lng=longitude,
            img=image_path is not None,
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

        # ─── Stage 5: CV Analysis (optional) ────────────────────────────
        cv_result_data = None
        if self._cv and image_path and self._cv.supports_category(category):
            try:
                cv_result = self._cv.predict(image_path, category)
                if cv_result:
                    cv_result_data = {
                        "detected_object": cv_result.detected_object,
                        "confidence": cv_result.confidence,
                        "visual_severity": cv_result.visual_severity,
                    }
                    logger.info(
                        "[PipelineService] Stage 5 (CV) complete — "
                        "obj={obj}, conf={conf}, severity={sev}",
                        obj=cv_result.detected_object,
                        conf=cv_result.confidence,
                        sev=cv_result.visual_severity,
                    )
            except Exception as exc:
                logger.warning("[PipelineService] Stage 5 (CV) failed (non-critical): {e}", e=str(exc)[:200])

        # ─── Stage 6: Incident + Priority (optional) ────────────────────
        incident_data = None
        if self._incident and self._db:
            try:
                from schemas.incident import IncidentCreate, IncidentMergeRequest
                from uuid import UUID

                # Build evidence from triage + CV
                evidence = {
                    "severity_evidence": triage_result.severity,
                    "nlp_confidence": 0.85,  # placeholder — real confidence from NLP agent
                }
                if cv_result_data:
                    evidence["visual_severity_evidence"] = cv_result_data["visual_severity"]
                    evidence["cv_confidence"] = cv_result_data["confidence"]

                if dup_result.incident_exists and dup_result.incident_id:
                    # Merge into existing incident
                    merge_req = IncidentMergeRequest(
                        incident_id=UUID(dup_result.incident_id),
                        complaint_id="pipeline",  # will be replaced with actual complaint ID
                        evidence_data=evidence,
                    )
                    inc_resp = await self._incident.merge_complaint(self._db, merge_req)
                    incident_data = {
                        "id": inc_resp.id,
                        "priority_level": inc_resp.priority_level,
                        "priority_score": inc_resp.priority_score,
                        "complaint_count": inc_resp.complaint_count,
                        "action": "merged",
                    }
                    logger.info(
                        "[PipelineService] Stage 6 (Incident) — merged into {id}, "
                        "priority={pri}",
                        id=inc_resp.id,
                        pri=inc_resp.priority_level,
                    )
                else:
                    # Create new incident
                    create_req = IncidentCreate(
                        title=triage_result.summary[:100] if triage_result.summary else "New Incident",
                        description=english_text,
                        category=category,
                        location_lat=latitude,
                        location_lng=longitude,
                        initial_complaint_id="pipeline",
                        evidence_data=evidence,
                    )
                    inc_resp = await self._incident.create_incident(self._db, create_req)
                    incident_data = {
                        "id": inc_resp.id,
                        "priority_level": inc_resp.priority_level,
                        "priority_score": inc_resp.priority_score,
                        "complaint_count": inc_resp.complaint_count,
                        "action": "created",
                    }
                    logger.info(
                        "[PipelineService] Stage 6 (Incident) — created {id}, "
                        "priority={pri}",
                        id=inc_resp.id,
                        pri=inc_resp.priority_level,
                    )

            except Exception as exc:
                logger.warning("[PipelineService] Stage 6 (Incident) failed (non-critical): {e}", e=str(exc)[:200])

        # ── Stage 7: Summarization (optional) ─────────────────────────────────
        # The SummarizationAgent expects INCIDENT-level data, so we build
        # SummarizationInput from the incident created/updated in Stage 6.
        final_summary = triage_result.summary

        if self._incident and self._db and incident_data:
            try:
                from agents.summarization.agent import SummarizationAgent
                from agents.summarization.schemas import (
                SummarizationInput,
                ComplaintSummary,
                TriageSummary,
                CVResult,
                TimelineEntry,
            )
                from uuid import UUID
                from datetime import datetime, timezone

                # -------------------------------------------------------------
                # 1. Get the incident ID produced by Stage 6
                # -------------------------------------------------------------
                incident_id = UUID(str(incident_data["id"]))

                # -------------------------------------------------------------
                # 2. Fetch the latest incident state + timeline
                # -------------------------------------------------------------
                incident = await self._incident.get_incident(
                    self._db,
                    incident_id,
                )

                # -------------------------------------------------------------
                # 3. Convert current complaint into ComplaintSummary
                # -------------------------------------------------------------
                complaint = ComplaintSummary(
                    complaint_id="pipeline",
                    description=english_text,
                    submitted_at=datetime.now(timezone.utc).isoformat(),
                    location=f"{latitude}, {longitude}",
                )

                # -------------------------------------------------------------
                # 4. Convert NLP result into TriageSummary
                # -------------------------------------------------------------
                triage = TriageSummary(
                    complaint_id="pipeline",
                    severity=str(triage_result.severity),
                    key_issues=triage_result.keywords,
                    affected_population=None,
                )
        
                # -------------------------------------------------------------
                # 5. Convert CV result if available
                # -------------------------------------------------------------
                cv_results = []

                if cv_result_data:
                    cv_results.append(
                        CVResult(
                            complaint_id="pipeline",
                            detection_type=cv_result_data["detected_object"],
                            confidence=float(cv_result_data["confidence"]),
                            description=(
                                f"Visual severity: "
                                f"{cv_result_data['visual_severity']}"
                            ),
                        )
                    )

                # -------------------------------------------------------------
                # 6. Convert incident timeline
                # -------------------------------------------------------------
                timeline = []

                for event in incident.timeline:
                    timeline.append(
                        TimelineEntry(
                            timestamp=event.created_at.isoformat(),
                            event_type=event.event_type,
                            description=event.title,
                        )
                    )

                # SummarizationInput requires at least one timeline event.
                if not timeline:
                    timeline.append(
                        TimelineEntry(
                            timestamp=incident.created_at.isoformat(),
                            event_type="INCIDENT_CREATED",
                            description="Incident created",
                        )
                    )

                # -------------------------------------------------------------
                # 7. Convert domain status → summarizer status
                # -------------------------------------------------------------
                status_map = {
                    "OPEN": "open",
                    "UNDER_REVIEW": "in_progress",
                    "IN_PROGRESS": "in_progress",
                    "RESOLVED": "resolved",
                    "CLOSED": "closed",
                }

                current_status = status_map.get(
                    str(incident.status).upper(),
                    "open",
                )

                # -------------------------------------------------------------
                # 8. Convert domain priority → summarizer priority
                # -------------------------------------------------------------
                priority_map = {
                    "CRITICAL": "critical",
                    "HIGH": "high",
                    "MEDIUM": "medium",
                    "LOW": "low",
                }

                priority = priority_map.get(
                    str(incident.priority_level).upper()
                    if incident.priority_level
                    else "MEDIUM",
                    "medium",
                )

                # -------------------------------------------------------------
                # 9. Build the SummarizationInput
                # -------------------------------------------------------------
                sum_input = SummarizationInput(
                    incident_id=str(incident.id),
                    trigger=(
                        "complaint.merged"
                        if dup_result.incident_exists
                        else "incident.updated"
                    ),
                    category=incident.category or category,
                    current_status=current_status,
                    priority=priority,
                    priority_explanation="Priority calculated by Priority Engine",
                    complaint_count=max(1, incident.complaint_count),
                    complaints=[complaint],
                    triage_summaries=[triage],
                    cv_results=cv_results,
                    timeline=timeline,
                    created_at=incident.created_at.isoformat(),
                    last_updated_at=incident.updated_at.isoformat(),
                )

                # -------------------------------------------------------------
                # 10. Run Summarization Agent
                # -------------------------------------------------------------
                summarizer = SummarizationAgent()

                sum_result = await summarizer.summarize(sum_input)

                if sum_result and sum_result.summary:
                    final_summary = sum_result.summary

                    logger.info(
                        "[PipelineService] Stage 7 (Summarization) complete "
                        "— len={l}",
                        l=len(final_summary),
                    )

            except Exception as exc:
                # Summarization is intentionally non-critical.
                # If it fails, we retain the NLP triage summary.
                logger.warning(
                    "[PipelineService] Stage 7 (Summarization) failed "
                    "(non-critical): {e}",
                    e=str(exc)[:500],
                )

        # ─── Assemble Response ──────────────────────────────────────────
        elapsed = time.monotonic() - pipeline_start
        logger.info(
            "[PipelineService] Pipeline complete — elapsed={t:.2f}s",
            t=elapsed,
        )

        result = {
            "incident_exists": dup_result.incident_exists,
            "incident_id": dup_result.incident_id,
            "structured_json": {
                "severity": triage_result.severity,
                "entities": triage_result.entities,
                "landmarks": triage_result.landmarks,
                "keywords": triage_result.keywords,
                "summary": final_summary,
                "embedding": embedding_vector,
            },
        }

        # Include optional enrichment data
        if cv_result_data:
            result["cv_analysis"] = cv_result_data
        if incident_data:
            result["incident"] = incident_data

        return result
