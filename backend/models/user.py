# =============================================================================
# models.user — User ORM model
# =============================================================================
# Represents an authenticated application user.  Roles determine what actions
# the user may perform across the system (RBAC).
#
# Relationships:
#   User (1) ──── (N) Complaint
#   User (1) ──── (N) Notification
# =============================================================================

from __future__ import annotations

from enum import Enum

from sqlalchemy import Boolean, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


# ---------------------------------------------------------------------------
# Enum — user roles
# ---------------------------------------------------------------------------
class UserRole(str, Enum):
    """Application roles that drive access control."""

    CITIZEN = "citizen"
    OFFICER = "officer"
    ADMIN = "admin"


# ---------------------------------------------------------------------------
# ORM model
# ---------------------------------------------------------------------------
class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Persistent representation of an application user.

    The ``password_hash`` column is never surfaced through any API schema.
    All password operations go through ``utils.security``.
    """

    __tablename__ = "users"

    name: Mapped[str] = mapped_column(String(128), nullable=False)
    email: Mapped[str] = mapped_column(
        String(256),
        unique=True,
        nullable=False,
        index=True,
        comment="Must be unique across all users; used as login identifier.",
    )
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(
        String(16),
        default=UserRole.CITIZEN.value,
        nullable=False,
        comment="citizen | officer | admin",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        comment="Soft-disable accounts without deleting them.",
    )

    # -- Relationships -------------------------------------------------------
    # String-based refs avoid circular imports at module load time.
    complaints: Mapped[list["Complaint"]] = relationship(  # type: ignore[name-defined]
        "Complaint",
        back_populates="user",
        lazy="select",
        cascade="all, delete-orphan",
    )
    notifications: Mapped[list["Notification"]] = relationship(  # type: ignore[name-defined]
        "Notification",
        back_populates="user",
        lazy="select",
        cascade="all, delete-orphan",
    )

    # -- Indexes -------------------------------------------------------------
    __table_args__ = (
        Index("ix_users_email_active", "email", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email} role={self.role}>"
