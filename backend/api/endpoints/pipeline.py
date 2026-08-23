# =============================================================================
# api.endpoints.pipeline — POST /pipeline (multipart/form-data)
# =============================================================================
# Full AI pipeline endpoint:
#   1. SpeechService   → transcript + english translation
#   2. NLPAgent        → structured triage JSON
#   3. EmbeddingService → embedding vector
#   4. DuplicateService → duplicate detection
#
# Returns combined PipelineResponse.
# =============================================================================

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from loguru import logger
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from services.pipeline_service import PipelineError, PipelineService
from utils.dependencies import get_db

router = APIRouter()


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------

class StructuredJSON(BaseModel):
    """Triage output + embedding vector."""

    severity: str = Field(..., description="Low | Medium | High | Critical")
    entities: list[str] = Field(default_factory=list, description="Named entities")
    landmarks: list[str] = Field(default_factory=list, description="Geographic locations")
    keywords: list[str] = Field(default_factory=list, description="Issue keywords")
    summary: str = Field(..., description="Officer-ready summary")
    embedding: list[float] = Field(
        default_factory=list,
        description="3072-dim embedding vector",
    )


class PipelineResponse(BaseModel):
    """Combined response from the full pipeline."""

    incident_exists: bool = Field(
        ...,
        description="True if the complaint matches an existing incident.",
    )
    incident_id: str | None = Field(
        None,
        description="Human-readable incident code (INC-xxx) if duplicate.",
    )
    structured_json: StructuredJSON = Field(
        ...,
        description="Triage output with severity, entities, landmarks, "
                    "keywords, summary, and embedding vector.",
    )


# ---------------------------------------------------------------------------
# Dependency: wire up the PipelineService
# ---------------------------------------------------------------------------

async def _get_pipeline_service(
    db: AsyncSession = Depends(get_db),
) -> PipelineService:
    """
    Build a PipelineService with all stages wired up.
    CV and Incident services are optional — degrade gracefully if unavailable.
    """
    from agents.duplicate.repository import DuplicateRepository
    from agents.duplicate.service import DuplicateService
    from agents.nlp.agent import NLPAgent
    from agents.nlp.groq_provider import GroqProvider
    from services.embedding_service import get_embedding_service
    from services.speech_service import SpeechService

    speech_service = SpeechService()
    nlp_agent = NLPAgent(provider=GroqProvider())
    embedding_service = get_embedding_service(session=db)
    duplicate_service = DuplicateService(
        embedding_service=embedding_service,
        repository=DuplicateRepository(session=db),
    )

    # Optional: CV Service
    cv_service = None
    try:
        from services.cv_service import CVService
        cv_service = CVService()
        if not cv_service.available:
            cv_service = None
    except Exception:
        pass

    # Optional: Incident Service
    incident_service = None
    try:
        from services.incident_service import IncidentService
        incident_service = IncidentService()
    except Exception:
        pass

    return PipelineService(
        speech_service=speech_service,
        nlp_agent=nlp_agent,
        embedding_service=embedding_service,
        duplicate_service=duplicate_service,
        cv_service=cv_service,
        incident_service=incident_service,
        db=db,
    )


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------

@router.post(
    "",
    response_model=PipelineResponse,
    summary="Run the full AI pipeline on an audio complaint",
    description=(
        "Accepts an audio file, category, and location via multipart/form-data. "
        "Processes through Speech → Triage → Embedding → Duplicate Detection "
        "and returns the combined result."
    ),
    responses={
        200: {
            "description": "Pipeline completed successfully",
            "content": {
                "application/json": {
                    "examples": {
                        "duplicate_found": {
                            "summary": "Duplicate detected",
                            "value": {
                                "incident_exists": True,
                                "incident_id": "INC-102",
                                "structured_json": {
                                    "severity": "High",
                                    "entities": ["CBIT Main Gate"],
                                    "landmarks": ["CBIT Main Gate"],
                                    "keywords": ["pothole", "bike", "accident"],
                                    "summary": "Large pothole near CBIT Main Gate causing bike accidents.",
                                    "embedding": [0.001, 0.002, "...3072 floats..."],
                                },
                            },
                        },
                        "new_complaint": {
                            "summary": "New complaint",
                            "value": {
                                "incident_exists": False,
                                "incident_id": None,
                                "structured_json": {
                                    "severity": "Medium",
                                    "entities": ["GHMC"],
                                    "landmarks": ["Miyapur Metro Station"],
                                    "keywords": ["garbage", "overflow"],
                                    "summary": "Garbage overflowing near Miyapur Metro Station.",
                                    "embedding": [0.003, 0.004, "...3072 floats..."],
                                },
                            },
                        },
                    },
                },
            },
        },
        400: {"description": "Invalid input (bad audio, missing fields)"},
        422: {"description": "Triage schema validation failed"},
        502: {"description": "External service failed (Speech/Triage/Embedding)"},
    },
)
async def run_pipeline(
    file: UploadFile = File(..., description="Audio file (wav, mp3, ogg, etc.)"),
    category: str = Form(..., description="Complaint category (Road, Garbage, etc.)"),
    latitude: float = Form(..., description="WGS-84 latitude"),
    longitude: float = Form(..., description="WGS-84 longitude"),
    pipeline: PipelineService = Depends(_get_pipeline_service),
) -> PipelineResponse:
    """
    POST /pipeline

    Full AI pipeline: Speech → Triage → Embedding → Duplicate Detection.

    Accepts multipart/form-data with:
        - file:      Audio file
        - category:  Complaint category
        - latitude:  Location latitude
        - longitude: Location longitude

    Returns combined duplicate status + structured triage JSON + embedding.
    """
    # --- Validate form fields ---
    if not category or not category.strip():
        raise HTTPException(status_code=400, detail="Category is required.")

    if not (-90.0 <= latitude <= 90.0):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid latitude: {latitude}. Must be [-90, 90].",
        )

    if not (-180.0 <= longitude <= 180.0):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid longitude: {longitude}. Must be [-180, 180].",
        )

    # --- Read file ---
    try:
        audio_data = await file.read()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to read uploaded file: {exc}")

    if not audio_data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    logger.info(
        "[POST /pipeline] Received — file={f}, size={s}, category={c}, "
        "lat={lat}, lng={lng}",
        f=file.filename,
        s=len(audio_data),
        c=category,
        lat=latitude,
        lng=longitude,
    )

    # --- Run pipeline ---
    try:
        result = await pipeline.run(
            audio_data=audio_data,
            filename=file.filename or "upload.wav",
            content_type=file.content_type or "audio/wav",
            category=category.strip(),
            latitude=latitude,
            longitude=longitude,
        )

        return PipelineResponse(
            incident_exists=result["incident_exists"],
            incident_id=result["incident_id"],
            structured_json=StructuredJSON(
                severity=result["structured_json"]["severity"],
                entities=result["structured_json"]["entities"],
                landmarks=result["structured_json"]["landmarks"],
                keywords=result["structured_json"]["keywords"],
                summary=result["structured_json"]["summary"],
                embedding=result["structured_json"]["embedding"],
            ),
        )

    except PipelineError as exc:
        logger.error(
            "[POST /pipeline] Failed at stage '{s}': {d}",
            s=exc.stage,
            d=exc.detail[:200],
        )
        raise HTTPException(status_code=exc.status_code, detail=exc.detail)

    except Exception as exc:
        logger.exception("[POST /pipeline] Unexpected error")
        raise HTTPException(status_code=500, detail="Internal server error.")
