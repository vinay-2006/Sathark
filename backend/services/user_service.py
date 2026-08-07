# =============================================================================
# services.user_service — User CRUD operations
# =============================================================================
# All direct database interactions for the User entity live here.
# Route handlers and AuthService call this — never touch the ORM directly.
# =============================================================================

from __future__ import annotations

from uuid import UUID

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import User, UserRole
from schemas.user import UserUpdate
from utils.exceptions import UserAlreadyExistsError, UserNotFoundError
from utils.security import hash_password


class UserService:
    """
    Service responsible for User entity persistence.

    Constructor-injected with ``AsyncSession`` — one instance per request.
    """

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    # ------------------------------------------------------------------
    # Reads
    # ------------------------------------------------------------------

    async def get_by_id(self, user_id: UUID | str) -> User:
        """
        Fetch a user by their UUID primary key.

        Raises:
            UserNotFoundError: If no user with the given id exists.
        """
        import uuid
        uid = uuid.UUID(str(user_id)) if isinstance(user_id, str) else user_id
        result = await self._db.execute(
            select(User).where(User.id == uid)
        )
        user = result.scalar_one_or_none()
        if user is None:
            raise UserNotFoundError(str(user_id))
        return user

    async def get_by_email(self, email: str) -> User | None:
        """
        Fetch a user by e-mail address, returning None if not found.

        Does NOT raise — callers decide how to handle the missing case.
        """
        result = await self._db.execute(
            select(User).where(User.email == email.lower())
        )
        return result.scalar_one_or_none()

    # ------------------------------------------------------------------
    # Writes
    # ------------------------------------------------------------------

    async def create_user(
        self,
        *,
        name: str,
        email: str,
        password: str,
        phone: str | None = None,
        role: str = UserRole.CITIZEN.value,
    ) -> User:
        """
        Create and persist a new user.

        Raises:
            UserAlreadyExistsError: If the e-mail is already registered.
        """
        existing = await self.get_by_email(email)
        if existing:
            raise UserAlreadyExistsError(email)

        user = User(
            name=name,
            email=email.lower(),
            phone=phone,
            password_hash=hash_password(password),
            role=role,
            is_active=True,
        )
        self._db.add(user)
        await self._db.commit()
        await self._db.refresh(user)
        logger.info("Created user id={} email={} role={}", user.id, user.email, user.role)
        return user

    async def update_user(self, user_id: UUID | str, payload: UserUpdate) -> User:
        """
        Apply partial updates to a user's own profile.

        Raises:
            UserNotFoundError: If no user with the given id exists.
        """
        user = await self.get_by_id(user_id)
        update_data = payload.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(user, field, value)
        await self._db.commit()
        await self._db.refresh(user)
        return user

    async def deactivate_user(self, user_id: UUID | str) -> User:
        """
        Soft-disable a user account.

        Raises:
            UserNotFoundError: If no user with the given id exists.
        """
        user = await self.get_by_id(user_id)
        user.is_active = False
        await self._db.commit()
        await self._db.refresh(user)
        logger.info("Deactivated user id={}", user.id)
        return user


# ---------------------------------------------------------------------------
# Dependency provider
# ---------------------------------------------------------------------------

def get_user_service(db: AsyncSession) -> UserService:
    """Return a UserService bound to the current request's DB session."""
    return UserService(db)
