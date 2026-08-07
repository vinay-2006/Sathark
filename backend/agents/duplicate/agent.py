# =============================================================================
# agents.duplicate.agent — Duplicate Detection Agent (Pipeline Stage 3)
# =============================================================================
# Wraps DuplicateService for the pipeline orchestrator interface.
#
# This agent is called by PipelineService.process() with a payload dict.
# It adapts the dict-based pipeline interface to the typed DuplicateService.
# =============================================================================

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from agents.base import BaseAgent
from agents.duplicate.repository import DuplicateRepository
from agents.duplicate.schemas import DuplicateCheckRequest
from agents.duplicate.service import DuplicateService

if TYPE_CHECKING:
    from services.embedding_service import EmbeddingService


class DuplicateAgent(BaseAgent):
    """
    Pipeline Stage 3 — Duplicate Detection.

    Determines whether an incoming complaint matches an existing open incident
    based on:
        1. Same category
        2. Location within 50m radius (Haversine)
        3. Cosine similarity ≥ configured threshold (0.85)

    Dependencies:
        - EmbeddingService (generates complaint embedding)
        - DuplicateRepository (queries incidents table via pgvector)
    """

    def __init__(
        self,
        embedding_service: EmbeddingService,
        session: AsyncSession,
    ) -> None:
        self._service = DuplicateService(
            embedding_service=embedding_service,
            repository=DuplicateRepository(session=session),
        )

    @property
    def name(self) -> str:
        return "DuplicateAgent"

    async def process(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Check the complaint for duplicates against existing incidents.

        Expected payload keys:
            - description   (str)   — Complaint text
            - category      (str)   — Complaint category
            - latitude      (float) — WGS-84 latitude
            - longitude     (float) — WGS-84 longitude

        Returns::

            {
                "incident_exists": bool,
                "incident_id": str | None,
                "similarity": float | None,
                "distance_meters": float | None,
            }
        """
        logger.info(
            "[{name}] Processing — category='{cat}'",
            name=self.name,
            cat=payload.get("category", "?"),
        )

        request = DuplicateCheckRequest(
            description=payload["description"],
            category=payload["category"],
            latitude=payload["latitude"],
            longitude=payload["longitude"],
        )

        response = await self._service.check(request)

        return response.model_dump()

    async def health_check(self) -> bool:
        """Check that the underlying embedding service is reachable."""
        try:
            return await self._service._embedding_service._provider.health_check()
        except Exception:
            return False
