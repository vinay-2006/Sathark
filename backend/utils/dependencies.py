# =============================================================================
# utils.dependencies — FastAPI dependency injection providers
# =============================================================================
# Centralised DI callables injected via ``Depends(...)`` across the app.
#
# Usage in a route:
#     @router.get("/items")
#     async def list_items(db: AsyncSession = Depends(get_db)):
#         ...
# =============================================================================

from __future__ import annotations

from typing import AsyncGenerator

from config.settings import get_settings

# ---------------------------------------------------------------------------
# Database session dependency
# ---------------------------------------------------------------------------

# TODO: Replace the stub below with a real async session factory once
#       SQLAlchemy + asyncpg is wired up (see utils.database).


async def get_db() -> AsyncGenerator:
    """
    Yield an async database session for the lifetime of a request.

    TODO:
        1. Import ``async_sessionmaker`` from ``utils.database``.
        2. Yield a session and ensure it is closed in the ``finally`` block.
    """
    # Placeholder — replace with real session:
    # async with async_session() as session:
    #     yield session
    yield None  # noqa: WPS444


# ---------------------------------------------------------------------------
# Redis dependency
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
# Settings dependency (already a singleton, but useful for DI overrides)
# ---------------------------------------------------------------------------


def get_settings_dep():
    """
    Return application settings.

    Exposed as a dependency so tests can override it via
    ``app.dependency_overrides[get_settings_dep] = ...``.
    """
    return get_settings()
