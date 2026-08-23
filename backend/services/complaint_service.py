# =============================================================================
# services.complaint_service — Complaint CRUD with RBAC and side-effects
# =============================================================================
# Implements the full complaint lifecycle.  RBAC rules and ownership checks
# are enforced here — the API layer only authenticates, never authorises.
#
# Side-effects (auto-triggered on write operations):
#   → TimelineService.log_event()       — audit trail
#   → NotificationService.create()      — in-app notifications
# =============================================================================

from __future__ import annotations

from uuid import UUID

from loguru import logger
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.complaint import Complaint
from models.notification import NotificationType
from models.user import UserRole
from schemas.complaint import (
    CITIZEN_EDITABLE_STATUSES,
    OFFICER_ALLOWED_TRANSITIONS,
    ComplaintCreate,
    ComplaintListResponse,
    ComplaintResponse,
    ComplaintUpdate,
)
from services.notification_service import NotificationService
from services.timeline_service import TimelineService
from utils.exceptions import AuthorizationError, ComplaintNotFoundError


class ComplaintService:
    """
    Service responsible for Complaint persistence and lifecycle management.

    All business rules (ownership, role permissions, status transitions)
    are enforced at this layer — never in the route handler.
    """

    def __init__(
        self,
        db: AsyncSession,
        notification_service: NotificationService,
        timeline_service: TimelineService,
    ) -> None:
        self._db = db
        self._notifications = notification_service
        self._timeline = timeline_service

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _get_or_404(self, complaint_id: UUID | str) -> Complaint:
        """Fetch a Complaint by ID or raise 404."""
        import uuid
        cid = uuid.UUID(str(complaint_id)) if isinstance(complaint_id, str) else complaint_id
        result = await self._db.execute(
            select(Complaint).where(Complaint.id == cid)
        )
        complaint = result.scalar_one_or_none()
        if complaint is None:
            raise ComplaintNotFoundError(str(complaint_id))
        return complaint

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------

    async def create(
        self,
        payload: ComplaintCreate,
        user_id: UUID | str,
    ) -> ComplaintResponse:
        """
        Persist a new complaint and trigger side-effects.

        Args:
            payload: Validated ``ComplaintCreate`` schema.
            user_id: UUID of the authenticated citizen.

        Returns:
            ``ComplaintResponse`` of the created complaint.
        """
        import uuid
        uid = uuid.UUID(str(user_id)) if isinstance(user_id, str) else user_id

        complaint = Complaint(
            user_id=uid,
            title=payload.title,
            text=payload.text,
            category=payload.category,
            modality=payload.modality.value,
            language=payload.language,
            latitude=payload.latitude,
            longitude=payload.longitude,
            address=payload.address,
            status="submitted",
            metadata_=payload.metadata,
        )
        self._db.add(complaint)
        await self._db.commit()
        await self._db.refresh(complaint)

        logger.info("Complaint created id={} user_id={}", complaint.id, uid)

        # -- Side-effects ----------------------------------------------------
        await self._timeline.log_event(
            complaint_id=complaint.id,
            event=f"Complaint '{payload.title}' submitted.",
            event_type="system",
            performed_by=user_id,
        )
        await self._notifications.create(
            user_id=user_id,
            title="Complaint Received",
            message=(
                f"Your complaint '{payload.title}' has been received and "
                "is pending review."
            ),
            notification_type=NotificationType.COMPLAINT_SUBMITTED,
        )

        # -- Incident Creation / Duplicate Linking -----------------------------
        try:
            from services.incident_service import IncidentService
            from schemas.incident import IncidentCreate, IncidentMergeRequest
            from models.incident import Incident
            inc_service = IncidentService()

            near_stmt = (
                select(Incident)
                .where(Incident.category == complaint.category)
                .where(Incident.status.in_(["OPEN", "IN_PROGRESS", "UNDER_REVIEW", "INVESTIGATING"]))
            )
            near_res = await self._db.execute(near_stmt)
            near_incidents = near_res.scalars().all()

            matched_inc = None
            if complaint.latitude and complaint.longitude:
                for inc in near_incidents:
                    if inc.latitude and inc.longitude:
                        dist = ((inc.latitude - complaint.latitude)**2 + (inc.longitude - complaint.longitude)**2)**0.5
                        if dist < 0.005:
                            matched_inc = inc
                            break

            if matched_inc:
                merge_req = IncidentMergeRequest(
                    incident_id=uuid.UUID(matched_inc.id),
                    complaint_id=str(complaint.id),
                )
                inc_resp = await inc_service.merge_complaint(self._db, merge_req)
                complaint.incident_id = uuid.UUID(inc_resp.id)
                logger.info("Merged complaint id={} into existing incident id={}", complaint.id, inc_resp.id)
            else:
                inc_req = IncidentCreate(
                    title=f"Incident: {complaint.title[:80]}",
                    description=complaint.text or complaint.title,
                    category=complaint.category or "Roads",
                    location_lat=complaint.latitude,
                    location_lng=complaint.longitude,
                    address=complaint.address or "Hyderabad",
                    initial_complaint_id=str(complaint.id),
                )
                inc_resp = await inc_service.create_incident(self._db, inc_req)
                complaint.incident_id = uuid.UUID(inc_resp.id)
                if inc_resp.priority_level:
                    complaint.priority = inc_resp.priority_level
                logger.info("Created new incident id={} for complaint id={}", inc_resp.id, complaint.id)

            await self._db.commit()
            await self._db.refresh(complaint)
        except Exception as inc_err:
            logger.warning("Auto incident linking failed for complaint {}: {}", complaint.id, inc_err)

        return ComplaintResponse.model_validate(complaint)

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    async def get_by_id(
        self,
        complaint_id: UUID | str,
        *,
        requesting_user_id: UUID | str,
        requesting_user_role: str,
    ) -> ComplaintResponse:
        """
        Retrieve a complaint by ID, enforcing ownership for citizens.

        Citizens may only view their own complaints.
        Officers and admins may view any complaint.
        """
        complaint = await self._get_or_404(complaint_id)

        if requesting_user_role == UserRole.CITIZEN.value:
            if str(complaint.user_id) != str(requesting_user_id):
                raise AuthorizationError("You can only view your own complaints.")

        return ComplaintResponse.model_validate(complaint)

    async def list_all(
        self,
        *,
        requesting_user_id: UUID | str,
        requesting_user_role: str,
        skip: int = 0,
        limit: int = 50,
        status_filter: str | None = None,
        category_filter: str | None = None,
    ) -> ComplaintListResponse:
        """
        Return paginated complaints.

        Citizens see only their own complaints.
        Officers and admins see all complaints.
        Supports optional status and category filters.
        """
        query = select(Complaint)

        import uuid
        if requesting_user_role == UserRole.CITIZEN.value:
            uid = uuid.UUID(str(requesting_user_id)) if isinstance(requesting_user_id, str) else requesting_user_id
            query = query.where(Complaint.user_id == uid)

        if status_filter:
            query = query.where(Complaint.status == status_filter)
        if category_filter:
            query = query.where(Complaint.category == category_filter)

        # Total count for pagination
        count_query = select(func.count()).select_from(query.subquery())
        count_result = await self._db.execute(count_query)
        total = count_result.scalar_one()

        # Paginated rows, newest first
        rows_result = await self._db.execute(
            query.order_by(Complaint.created_at.desc()).offset(skip).limit(limit)
        )
        complaints = rows_result.scalars().all()

        return ComplaintListResponse(
            items=[ComplaintResponse.model_validate(c) for c in complaints],
            total=total,
            skip=skip,
            limit=limit,
        )

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    async def update(
        self,
        complaint_id: UUID | str,
        payload: ComplaintUpdate,
        *,
        requesting_user_id: UUID | str,
        requesting_user_role: str,
    ) -> ComplaintResponse:
        """
        Apply partial updates to a complaint, enforcing RBAC rules.

        Rules:
          - Citizen: can only edit own complaints that are still in SUBMITTED status.
          - Officer: can update status (officer-allowed transitions only); cannot
                     change core content fields.
          - Admin:   full access.

        Raises:
            ComplaintNotFoundError: If the complaint does not exist.
            AuthorizationError:     If the requesting user lacks permission.
        """
        complaint = await self._get_or_404(complaint_id)
        role = requesting_user_role

        if role == UserRole.CITIZEN.value:
            # Ownership check
            if str(complaint.user_id) != str(requesting_user_id):
                raise AuthorizationError("You can only edit your own complaints.")
            # Status check — citizens can only edit before processing starts
            if complaint.status not in CITIZEN_EDITABLE_STATUSES:
                raise AuthorizationError(
                    "Complaints can only be edited before they are processed."
                )
            # Citizens cannot change status
            if payload.status is not None:
                raise AuthorizationError("Citizens cannot change complaint status.")

        elif role == UserRole.OFFICER.value:
            # Officers may only transition status, not edit content
            if payload.status and payload.status not in OFFICER_ALLOWED_TRANSITIONS:
                raise AuthorizationError(
                    f"Officers can only set status to one of: "
                    f"{', '.join(sorted(OFFICER_ALLOWED_TRANSITIONS))}."
                )

        # Apply updates
        update_data = payload.model_dump(exclude_unset=True)
        old_status = complaint.status

        for field, value in update_data.items():
            # ORM column is metadata_ (underscore suffix) but schema uses metadata
            if field == "metadata":
                complaint.metadata_ = value
            else:
                setattr(complaint, field, value)

        await self._db.commit()
        await self._db.refresh(complaint)

        logger.info("Complaint updated id={} by user_id={}", complaint.id, requesting_user_id)

        # -- Side-effects ----------------------------------------------------
        new_status = complaint.status
        if new_status != old_status:
            await self._timeline.log_event(
                complaint_id=complaint.id,
                event=f"Status changed from '{old_status}' to '{new_status}'.",
                event_type="status_change",
                performed_by=requesting_user_id,
            )
            await self._notifications.create(
                user_id=complaint.user_id,
                title="Complaint Updated",
                message=(
                    f"Your complaint '{complaint.title}' status has been "
                    f"updated to '{new_status}'."
                ),
                notification_type=NotificationType.COMPLAINT_UPDATED,
            )

            # Special notification for resolved/rejected
            if new_status == "resolved":
                await self._notifications.create(
                    user_id=complaint.user_id,
                    title="Complaint Resolved",
                    message=(
                        f"Your complaint '{complaint.title}' has been resolved. "
                        "Thank you for your report."
                    ),
                    notification_type=NotificationType.COMPLAINT_RESOLVED,
                )
        else:
            await self._timeline.log_event(
                complaint_id=complaint.id,
                event="Complaint details updated.",
                event_type="system",
                performed_by=requesting_user_id,
            )

        return ComplaintResponse.model_validate(complaint)

    # ------------------------------------------------------------------
    # File attachment
    # ------------------------------------------------------------------

    async def attach_image(
        self,
        complaint_id: UUID | str,
        image_path: str,
        *,
        requesting_user_id: UUID | str,
        requesting_user_role: str,
    ) -> ComplaintResponse:
        """
        Set the image_url on a complaint and log a timeline event.

        Citizens can only attach images to their own complaints.
        """
        complaint = await self._get_or_404(complaint_id)

        if requesting_user_role == UserRole.CITIZEN.value:
            if str(complaint.user_id) != str(requesting_user_id):
                raise AuthorizationError("You can only upload images to your own complaints.")

        complaint.image_url = image_path
        await self._db.commit()
        await self._db.refresh(complaint)

        await self._timeline.log_event(
            complaint_id=complaint.id,
            event="Image attached to complaint.",
            event_type="file_upload",
            performed_by=requesting_user_id,
        )
        return ComplaintResponse.model_validate(complaint)

    async def attach_audio(
        self,
        complaint_id: UUID | str,
        audio_path: str,
        *,
        requesting_user_id: UUID | str,
        requesting_user_role: str,
    ) -> ComplaintResponse:
        """
        Set the audio_url on a complaint and log a timeline event.

        Citizens can only attach audio to their own complaints.
        """
        complaint = await self._get_or_404(complaint_id)

        if requesting_user_role == UserRole.CITIZEN.value:
            if str(complaint.user_id) != str(requesting_user_id):
                raise AuthorizationError("You can only upload audio to your own complaints.")

        complaint.audio_url = audio_path
        await self._db.commit()
        await self._db.refresh(complaint)

        await self._timeline.log_event(
            complaint_id=complaint.id,
            event="Audio recording attached to complaint.",
            event_type="file_upload",
            performed_by=requesting_user_id,
        )
        return ComplaintResponse.model_validate(complaint)


# ---------------------------------------------------------------------------
# Dependency provider
# ---------------------------------------------------------------------------

def get_complaint_service(
    db: AsyncSession,
    notification_service: NotificationService,
    timeline_service: TimelineService,
) -> ComplaintService:
    """Return a ComplaintService bound to the current DB session and services."""
    return ComplaintService(db, notification_service, timeline_service)
