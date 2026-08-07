# =============================================================================
# schemas.auth — Authentication request / response schemas
# =============================================================================
# These are pure transport objects for the /auth endpoints.
#
# Security rules:
#   - Password is accepted only in RegisterRequest / LoginRequest.
#   - It is NEVER returned in any response schema.
#   - The UserResponse in LoginResponse delegates to schemas.user.
# =============================================================================

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field, field_validator

from schemas.user import UserResponse


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------
class RegisterRequest(BaseModel):
    """Payload for creating a new user account."""

    name: str = Field(
        ...,
        min_length=2,
        max_length=128,
        description="Full display name of the user.",
        examples=["Arjun Sharma"],
    )
    email: EmailStr = Field(
        ...,
        description="Primary e-mail used as the login identifier.",
        examples=["arjun@example.com"],
    )
    phone: str | None = Field(
        None,
        min_length=7,
        max_length=20,
        description="Optional mobile number in E.164 format.",
        examples=["+919876543210"],
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Plain-text password (hashed server-side; never stored or returned).",
    )
    role: str = Field(
        "citizen",
        description="Requested role — citizen | officer | admin.",
        examples=["citizen"],
    )

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        """Ensure the requested role is a recognised value."""
        allowed = {"citizen", "officer", "admin"}
        if v.lower() not in allowed:
            raise ValueError(f"Role must be one of: {', '.join(sorted(allowed))}.")
        return v.lower()

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        """Basic password strength enforcement."""
        if v.isdigit():
            raise ValueError("Password must not consist of digits only.")
        return v


class LoginRequest(BaseModel):
    """Payload for logging in with e-mail and password."""

    email: EmailStr = Field(
        ...,
        description="Registered e-mail address.",
        examples=["arjun@example.com"],
    )
    password: str = Field(
        ...,
        min_length=1,
        description="Account password.",
    )


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------
class LoginResponse(BaseModel):
    """Returned on successful login — includes the JWT and user details."""

    access_token: str = Field(..., description="Bearer token for subsequent requests.")
    token_type: str = Field("bearer", description="Always 'bearer'.")
    user: UserResponse = Field(..., description="Authenticated user's public profile.")
