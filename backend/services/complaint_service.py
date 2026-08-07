# =============================================================================
# services.complaint_service — CRUD operations for complaints
# =============================================================================
# Encapsulates all direct database interactions for the Complaint entity.
# Routes should never touch the ORM directly — they call this service.
#
# TODO:
#   - Implement create / get / list / update / delete methods.
#   - Wire up the async session from ``get_db`` dependency.
# =============================================================================

from __future__ import annotations

from uuid import UUID

from loguru import logger

from schemas.complaint import ComplaintCreate, ComplaintResponse


class ComplaintService:
    """
    Service responsible for Complaint persistence.

    Injected into route handlers via FastAPI's dependency injection:

        @router.post("/complaints")
        async def create(
            payload: ComplaintCreate,
            service: ComplaintService = Depends(get_complaint_service),
        ):
            return await service.create(payload)
    """

    # TODO: Accept ``AsyncSession`` via __init__ for constructor-injection.

    async def create(self, payload: ComplaintCreate) -> ComplaintResponse:
        """
        Persist a new complaint and return its response representation.

        TODO: Implement ORM insert + commit.
        """
        logger.info("Creating complaint — modality={}", payload.modality)
        raise NotImplementedError("ComplaintService.create is not yet implemented.")

    async def get_by_id(self, complaint_id: UUID) -> ComplaintResponse:
        """
        Retrieve a single complaint by its UUID.

        TODO: Implement ORM select + 404 handling.
        """
        raise NotImplementedError("ComplaintService.get_by_id is not yet implemented.")

    async def list_all(self, skip: int = 0, limit: int = 50) -> list[ComplaintResponse]:
        """
        Return a paginated list of complaints.

        TODO: Implement ORM query with offset/limit.
        """
        raise NotImplementedError("ComplaintService.list_all is not yet implemented.")

    async def update_status(self, complaint_id: UUID, status: str) -> ComplaintResponse:
        """
        Transition a complaint to a new status.

        TODO: Add status-transition validation (state machine).
        """
        raise NotImplementedError("ComplaintService.update_status is not yet implemented.")


# ---------------------------------------------------------------------------
# Dependency provider
# ---------------------------------------------------------------------------
def get_complaint_service() -> ComplaintService:
    """FastAPI dependency that returns a ComplaintService instance."""
    # TODO: Inject AsyncSession here once DB is wired up.
    return ComplaintService()
