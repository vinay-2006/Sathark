# =============================================================================
# agents.duplicate.service — Duplicate Detection workflow
# =============================================================================
# Orchestrates the duplicate detection pipeline:
#
#   validate → EmbeddingService → Repository → decision → response
#
# What this service does:
#   - Validates the incoming request
#   - Delegates embedding generation to EmbeddingService
#   - Delegates DB queries to DuplicateRepository
#   - Applies the similarity threshold to make a duplicate decision
#   - Returns a DuplicateCheckResponse
#
# What this service does NOT do:
#   - Generate embeddings directly
#   - Create incidents
#   - Execute SQL
# =============================================================================

from __future__ import annotations

from typing import TYPE_CHECKING

from loguru import logger

from agents.duplicate.constants import (
    LOCATION_RADIUS_METERS,
    SIMILARITY_THRESHOLD,
)
from agents.duplicate.exceptions import (
    DuplicateDetectionError,
    EmbeddingFailedError,
    InvalidCategoryError,
    InvalidCoordinatesError,
)
from agents.duplicate.repository import DuplicateRepository
from agents.duplicate.schemas import (
    CandidateIncident,
    DuplicateCheckRequest,
    DuplicateCheckResponse,
)
from agents.embedding.schemas import EmbeddingInput

if TYPE_CHECKING:
    from services.embedding_service import EmbeddingService

from utils.embedding_metrics import metrics as emb_metrics


class DuplicateService:
    """
    Async service that determines whether a complaint is a duplicate of an
    existing incident.

    Architecture::

        POST /duplicate
              │
              ▼
        DuplicateService.check()
              │
              ├─ 1. validate(request)
              │
              ├─ 2. EmbeddingService.embed(description)   ← existing service
              │     └─ returns vector (3072-dim)
              │
              ├─ 3. DuplicateRepository.find_candidates()
              │     └─ WHERE category AND Haversine ≤ 50m
              │     └─ ORDER BY cosine_distance ASC
              │
              ├─ 4. Pick best match
              │     └─ similarity ≥ threshold → DUPLICATE
              │     └─ else → NOT DUPLICATE
              │
              └─ 5. Return DuplicateCheckResponse

    Dependencies are constructor-injected for unit testability.
    """

    def __init__(
        self,
        embedding_service: EmbeddingService,
        repository: DuplicateRepository,
    ) -> None:
        self._embedding_service = embedding_service
        self._repository = repository
        logger.info("[DuplicateService] Initialised")

    async def check(self, request: DuplicateCheckRequest) -> DuplicateCheckResponse:
        """
        Determine whether a complaint is a duplicate of an existing incident.

        Steps:
            1. Validate request fields.
            2. Generate embedding via EmbeddingService.
            3. Query repository for nearby, same-category incidents.
            4. Select the best match by cosine similarity.
            5. Apply similarity threshold to make decision.

        Args:
            request: Validated DuplicateCheckRequest.

        Returns:
            DuplicateCheckResponse with incident_exists, incident_id,
            similarity, and distance_meters.

        Raises:
            InvalidCoordinatesError: Bad lat/lng values.
            InvalidCategoryError:    Empty category.
            EmbeddingFailedError:    Embedding generation failed.
            DuplicateDetectionError: Unexpected error.
        """
        logger.info(
            "[DuplicateService] Checking duplicate — category='{cat}', "
            "lat={lat}, lng={lng}, chars={c}",
            cat=request.category,
            lat=request.latitude,
            lng=request.longitude,
            c=len(request.description),
        )

        # --- 1. Validate ---
        self._validate(request)

        # --- 2. Generate embedding ---
        try:
            embed_result = await self._embedding_service.embed(
                EmbeddingInput(
                    text=request.description,
                )
            )
            embedding_vector = embed_result.embedding
        except Exception as exc:
            logger.error(
                "[DuplicateService] Embedding failed: {err}",
                err=str(exc)[:120],
            )
            raise EmbeddingFailedError(detail=str(exc)) from exc

        logger.debug(
            "[DuplicateService] Embedding generated — dim={dim}, id={eid}",
            dim=len(embedding_vector),
            eid=embed_result.embedding_id,
        )

        # --- 3. Query repository ---
        candidates = await self._repository.find_candidates(
            embedding=embedding_vector,
            category=request.category,
            latitude=request.latitude,
            longitude=request.longitude,
            radius_meters=LOCATION_RADIUS_METERS,
        )

        # --- 4. No candidates at all ---
        if not candidates:
            logger.info("[DuplicateService] No nearby incidents found → NOT DUPLICATE")
            return DuplicateCheckResponse(
                incident_exists=False,
                incident_id=None,
                similarity=None,
                distance_meters=None,
            )

        # --- 5. Select best match and apply threshold ---
        best = candidates[0]  # already sorted by cosine_distance ASC
        similarity = best.similarity

        logger.info(
            "[DuplicateService] Best match: {code} — sim={sim:.4f}, dist={d:.1f}m",
            code=best.incident_code,
            sim=similarity,
            d=best.distance_meters,
        )

        # Record similarity event for metrics / dashboards
        emb_metrics.record_similarity(
            score=similarity,
            is_duplicate=similarity >= SIMILARITY_THRESHOLD,
            threshold=SIMILARITY_THRESHOLD,
        )

        if similarity >= SIMILARITY_THRESHOLD:
            logger.info(
                "[DuplicateService] DUPLICATE detected → {code} "
                "(sim={sim:.4f} >= {thr})",
                code=best.incident_code,
                sim=similarity,
                thr=SIMILARITY_THRESHOLD,
            )
            return DuplicateCheckResponse(
                incident_exists=True,
                incident_id=best.incident_code,
                similarity=round(similarity, 4),
                distance_meters=best.distance_meters,
            )

        # Below threshold — not a duplicate, but still report best match score
        logger.info(
            "[DuplicateService] NOT duplicate — best sim={sim:.4f} < {thr}",
            sim=similarity,
            thr=SIMILARITY_THRESHOLD,
        )
        return DuplicateCheckResponse(
            incident_exists=False,
            incident_id=None,
            similarity=round(similarity, 4),
            distance_meters=None,
        )

    # -----------------------------------------------------------------------
    # Validation
    # -----------------------------------------------------------------------

    @staticmethod
    def _validate(request: DuplicateCheckRequest) -> None:
        """
        Validate request fields that Pydantic constraints don't fully cover.

        Raises:
            InvalidCoordinatesError: If lat/lng are out of range.
            InvalidCategoryError:    If category is effectively empty.
        """
        if not (-90.0 <= request.latitude <= 90.0) or \
           not (-180.0 <= request.longitude <= 180.0):
            raise InvalidCoordinatesError(request.latitude, request.longitude)

        if not request.category or not request.category.strip():
            raise InvalidCategoryError(request.category)
