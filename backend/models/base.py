# =============================================================================
# models.base — Declarative base & shared mixins
# =============================================================================
# All ORM models inherit from ``Base``.
#
# TODO: Add common mixins (e.g. TimestampMixin, SoftDeleteMixin) as the
#       schema grows.
# =============================================================================

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Application-wide declarative base."""

    pass


class TimestampMixin:
    """
    Mixin that adds ``created_at`` and ``updated_at`` columns.

    Include in any model that needs automatic timestamps:

        class Complaint(TimestampMixin, Base):
            ...
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        onupdate=func.now(),
        nullable=True,
    )


class UUIDPrimaryKeyMixin:
    """Mixin that provides a UUID primary key column named ``id``."""

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
