# =============================================================================
# utils.database — Async database engine & session factory
# =============================================================================
# Provides the async SQLAlchemy engine and session maker used by the
# ``get_db`` dependency.
#
# TODO: Wire this up in the application lifespan handler so the engine is
#       created on startup and disposed on shutdown.
# =============================================================================

from __future__ import annotations

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from config.settings import get_settings

settings = get_settings()

# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------
engine = create_async_engine(
    settings.database_url,
    echo=settings.database_echo,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
)

# ---------------------------------------------------------------------------
# Session factory
# ---------------------------------------------------------------------------
async_session = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
async def dispose_engine() -> None:
    """Dispose the engine's connection pool (call on shutdown)."""
    await engine.dispose()
