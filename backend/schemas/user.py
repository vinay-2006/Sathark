# =============================================================================
# schemas.user — User-facing schemas (never expose password_hash)
# =============================================================================

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


# ---------------------------------------------------------------------------
# Response
# ---------------------------------------------------------------------------
class UserResponse(BaseModel):
    """Public profile of a user — safe to return in API responses."""

    id: UUID
    name: str
    email: EmailStr
    phone: str | None = None
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------
class UserUpdate(BaseModel):
    """Partial update payload for a user's own profile."""

    name: str | None = Field(None, min_length=2, max_length=128)
    phone: str | None = Field(None, min_length=7, max_length=20)
