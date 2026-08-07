# =============================================================================
# services.notification_service — Notification CRUD operations
# =============================================================================
# Notifications are always created by the system (via complaint lifecycle
# events) — never by direct user action.
#
# Usage from other services:
#     await notification_service.create(
#         user_id=user_id,
#         title="Complaint Received",
#         message="Your complaint has been submitted successfully.",
#         type=NotificationType.COMPLAINT_SUBMITTED,
#     )
# =============================================================================

from __future__ import annotations

from uuid import UUID

from loguru import logger
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.notification import Notification, NotificationType
from schemas.notification import NotificationListResponse, NotificationResponse
from utils.exceptions import SatharkError, UserNotFoundError


class NotificationService:
    """
    Service responsible for in-app notification persistence.

    Injected with ``AsyncSession`` — one instance per request.
    """

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    # ------------------------------------------------------------------
    # Reads
    # ------------------------------------------------------------------

    async def list_for_user(
        self,
        user_id: UUID | str,
        skip: int = 0,
        limit: int = 50,
    ) -> NotificationListResponse:
        """
        Return paginated notifications for a user, newest first.

        Also returns the total unread count for badge rendering.
        """
        import uuid
        uid = uuid.UUID(str(user_id)) if isinstance(user_id, str) else user_id

        # Total count
        count_result = await self._db.execute(
            select(func.count()).select_from(Notification).where(Notification.user_id == uid)
        )
        total = count_result.scalar_one()

        # Unread count
        unread_result = await self._db.execute(
            select(func.count())
            .select_from(Notification)
            .where(Notification.user_id == uid, Notification.is_read.is_(False))
        )
        unread_count = unread_result.scalar_one()

        # Paginated rows
        rows_result = await self._db.execute(
            select(Notification)
            .where(Notification.user_id == uid)
            .order_by(Notification.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        notifications = rows_result.scalars().all()

        return NotificationListResponse(
            items=[NotificationResponse.model_validate(n) for n in notifications],
            total=total,
            unread_count=unread_count,
        )

    async def get_by_id(self, notification_id: UUID | str, user_id: UUID | str) -> Notification:
        """
        Fetch a single notification, verifying ownership.

        Raises:
            SatharkError (404): If notification not found or doesn't belong to user.
        """
        import uuid
        nid = uuid.UUID(str(notification_id)) if isinstance(notification_id, str) else notification_id
        uid = uuid.UUID(str(user_id)) if isinstance(user_id, str) else user_id

        result = await self._db.execute(
            select(Notification).where(
                Notification.id == nid,
                Notification.user_id == uid,
            )
        )
        notification = result.scalar_one_or_none()
        if notification is None:
            raise SatharkError(
                f"Notification '{notification_id}' not found.",
                status_code=404,
            )
        return notification

    # ------------------------------------------------------------------
    # Writes
    # ------------------------------------------------------------------

    async def create(
        self,
        *,
        user_id: UUID | str,
        title: str,
        message: str,
        notification_type: NotificationType = NotificationType.GENERAL,
    ) -> Notification:
        """
        Persist a new notification for a user.

        Args:
            user_id:            Target user's UUID.
            title:              Short notification heading.
            message:            Detailed notification body.
            notification_type:  ``NotificationType`` enum value.

        Returns:
            The persisted Notification ORM object.
        """
        import uuid
        uid = uuid.UUID(str(user_id)) if isinstance(user_id, str) else user_id

        notification = Notification(
            user_id=uid,
            title=title,
            message=message,
            type=notification_type.value,
            is_read=False,
        )
        self._db.add(notification)
        await self._db.commit()
        await self._db.refresh(notification)
        logger.debug(
            "Notification created user_id={} type={}",
            user_id,
            notification_type.value,
        )
        return notification

    async def mark_read(
        self,
        notification_id: UUID | str,
        user_id: UUID | str,
    ) -> Notification:
        """
        Mark a specific notification as read.

        Verifies the notification belongs to the requesting user before updating.
        """
        notification = await self.get_by_id(notification_id, user_id)
        notification.is_read = True
        await self._db.commit()
        await self._db.refresh(notification)
        return notification

    async def mark_all_read(self, user_id: UUID | str) -> int:
        """
        Mark all unread notifications for a user as read.

        Returns:
            Number of notifications updated.
        """
        import uuid
        uid = uuid.UUID(str(user_id)) if isinstance(user_id, str) else user_id
        result = await self._db.execute(
            select(Notification).where(
                Notification.user_id == uid,
                Notification.is_read.is_(False),
            )
        )
        notifications = result.scalars().all()
        for n in notifications:
            n.is_read = True
        await self._db.commit()
        return len(notifications)


# ---------------------------------------------------------------------------
# Dependency provider
# ---------------------------------------------------------------------------

def get_notification_service(db: AsyncSession) -> NotificationService:
    """Return a NotificationService bound to the current DB session."""
    return NotificationService(db)
