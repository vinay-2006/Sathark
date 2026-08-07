# =============================================================================
# utils.dependencies — FastAPI dependency injection providers
# =============================================================================
# Centralised DI callables injected via ``Depends(...)`` across the app.
#
# Provides:
#   get_db()            — async database session (replaces the previous stub)
#   get_current_user()  — JWT authentication → User ORM object
#   require_role()      — role-based authorization factory
#   get_settings_dep()  — settings singleton (for test overrides)
#
# Usage in a route:
#     @router.get("/items")
#     async def list_items(
#         db: AsyncSession = Depends(get_db),
#         current_user: User = Depends(get_current_user),
#     ):
#         ...
#
#     # Role-restricted endpoint:
#     @router.get("/admin-only")
#     async def admin_view(
#         current_user: User = Depends(require_role(UserRole.ADMIN)),
#     ):
#         ...
# =============================================================================

from __future__ import annotations

from typing import AsyncGenerator, Callable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import get_settings
from models.user import User, UserRole
from utils.database import async_session
from utils.exceptions import AuthenticationError, AuthorizationError
from utils.security import decode_token

# ---------------------------------------------------------------------------
# HTTP Bearer extractor (no auto_error so we can return a clean message)
# ---------------------------------------------------------------------------
_bearer = HTTPBearer(auto_error=False)


# ---------------------------------------------------------------------------
# Database session dependency
# ---------------------------------------------------------------------------

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Yield an async database session scoped to the lifetime of a single request.

    The session is always closed in the ``finally`` block, even if the handler
    raises.  ``expire_on_commit=False`` is set in the session factory so that
    ORM objects remain accessible after ``await db.commit()``.
    """
    async with async_session() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ---------------------------------------------------------------------------
# Authentication dependency
# ---------------------------------------------------------------------------

async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Validate the Bearer JWT and return the authenticated User ORM object.

    Raises:
        AuthenticationError (401): If the token is missing, invalid, or
                                   references a non-existent / inactive user.
    """
    if credentials is None:
        raise AuthenticationError("Authentication credentials were not provided.")

    try:
        user_id = decode_token(credentials.credentials)
    except ValueError as exc:
        raise AuthenticationError(str(exc)) from exc

    # Import here to break the potential module-load cycle
    import uuid
    from sqlalchemy import select
    try:
        user_uuid = uuid.UUID(user_id)
    except ValueError:
        raise AuthenticationError("Malformed token subject UUID.")
    result = await db.execute(select(User).where(User.id == user_uuid))
    user: User | None = result.scalar_one_or_none()

    if user is None:
        raise AuthenticationError("User associated with this token no longer exists.")
    if not user.is_active:
        raise AuthenticationError("This account has been deactivated.")

    return user


async def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """
    Like ``get_current_user`` but returns None instead of raising when
    no credentials are provided.  Used for endpoints that work for both
    authenticated and anonymous users.
    """
    if credentials is None:
        return None
    return await get_current_user(credentials=credentials, db=db)


# ---------------------------------------------------------------------------
# Authorization dependency factory
# ---------------------------------------------------------------------------

def require_role(*roles: UserRole) -> Callable:
    """
    Return a FastAPI dependency that enforces role-based access control.

    Usage:
        @router.get("/officers-only")
        async def view(
            current_user: User = Depends(require_role(UserRole.OFFICER, UserRole.ADMIN))
        ):
            ...

    Args:
        *roles: One or more ``UserRole`` enum values that are permitted.

    Returns:
        An async dependency callable that returns the authenticated User if
        they have one of the required roles, or raises AuthorizationError.
    """
    allowed_values = {r.value for r in roles}

    async def _role_checker(
        current_user: User = Depends(get_current_user),
    ) -> User:
        if current_user.role not in allowed_values:
            raise AuthorizationError(
                f"This action requires one of the following roles: "
                f"{', '.join(sorted(allowed_values))}."
            )
        return current_user

    return _role_checker


# ---------------------------------------------------------------------------
# Redis dependency (placeholder — implement when Redis is wired up)
# ---------------------------------------------------------------------------

async def get_redis() -> AsyncGenerator:
    """
    Yield a Redis connection for the lifetime of a request.

    TODO:
        1. Create a global ``redis.asyncio.Redis`` pool in a lifespan handler.
        2. Yield a connection from that pool here.
    """
    yield None  # noqa: WPS444


# ---------------------------------------------------------------------------
# Settings dependency (singleton, but useful for DI overrides in tests)
# ---------------------------------------------------------------------------

def get_settings_dep():
    """
    Return application settings.

    Exposed as a dependency so tests can override it via
    ``app.dependency_overrides[get_settings_dep] = ...``.
    """
    return get_settings()
