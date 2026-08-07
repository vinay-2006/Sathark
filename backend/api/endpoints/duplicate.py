# =============================================================================
# api.endpoints.duplicate — POST /duplicate endpoint
# =============================================================================
# Exposes the Duplicate Detection Agent as a REST API.
#
# Flow:
#   POST /duplicate → validate → EmbeddingService → Repository → decision
# =============================================================================

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from agents.duplicate.exceptions import (
    DuplicateDetectionError,
    EmbeddingFailedError,
    InvalidCategoryError,
    InvalidCoordinatesError,
    RepositoryError,
)
from agents.duplicate.repository import DuplicateRepository
from agents.duplicate.schemas import DuplicateCheckRequest, DuplicateCheckResponse
from agents.duplicate.service import DuplicateService
from utils.dependencies import get_db

router = APIRouter()


async def _get_duplicate_service(
    db: AsyncSession = Depends(get_db),
) -> DuplicateService:
    """
    FastAPI dependency that wires up the DuplicateService with its
    EmbeddingService and DuplicateRepository dependencies.
    """
    from services.embedding_service import get_embedding_service

    embedding_service = get_embedding_service(session=db)
    repository = DuplicateRepository(session=db)
    return DuplicateService(
        embedding_service=embedding_service,
        repository=repository,
    )


@router.post(
    "",
    response_model=DuplicateCheckResponse,
    summary="Check if a complaint is a duplicate of an existing incident",
    description=(
        "Accepts a complaint description, category, and location. "
        "Generates an embedding, searches for nearby open incidents with "
        "the same category, and returns whether a duplicate was found."
    ),
    responses={
        200: {
            "description": "Duplicate check result",
            "content": {
                "application/json": {
                    "examples": {
                        "duplicate_found": {
                            "summary": "Duplicate exists",
                            "value": {
                                "incident_exists": True,
                                "incident_id": "INC-102",
                                "similarity": 0.91,
                                "distance_meters": 18.2,
                            },
                        },
                        "no_duplicate": {
                            "summary": "No duplicate",
                            "value": {
                                "incident_exists": False,
                                "incident_id": None,
                                "similarity": 0.73,
                                "distance_meters": None,
                            },
                        },
                    }
                }
            },
        },
        400: {"description": "Invalid input (bad coordinates, empty category)"},
        502: {"description": "Embedding generation failed"},
    },
)
async def check_duplicate(
    request: DuplicateCheckRequest,
    service: DuplicateService = Depends(_get_duplicate_service),
) -> DuplicateCheckResponse:
    """
    Check whether a complaint matches an existing open incident.

    Duplicate criteria:
        1. Same category
        2. Location within 50m (Haversine)
        3. Cosine similarity ≥ 0.85 (configurable)
    """
    try:
        result = await service.check(request)
        return result

    except InvalidCoordinatesError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except InvalidCategoryError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except EmbeddingFailedError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    except RepositoryError as exc:
        logger.error("[POST /duplicate] Repository error: {e}", e=str(exc)[:120])
        raise HTTPException(status_code=500, detail="Internal database error.")

    except DuplicateDetectionError as exc:
        logger.error("[POST /duplicate] Detection error: {e}", e=str(exc)[:120])
        raise HTTPException(status_code=exc.status_code, detail=str(exc))

    except Exception as exc:
        logger.exception("[POST /duplicate] Unexpected error")
        raise HTTPException(status_code=500, detail="Internal server error.")
