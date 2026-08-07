# =============================================================================
# api.endpoints.auth — Authentication endpoints
# =============================================================================
# Thin HTTP layer — all business logic delegated to AuthService.
#
# Endpoints:
#   POST /auth/register  — create a new account
#   POST /auth/login     — authenticate and receive a JWT
# =============================================================================

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from schemas.auth import LoginRequest, LoginResponse, RegisterRequest
from schemas.common import APIResponse, ok
from schemas.user import UserResponse
from services.auth_service import AuthService, get_auth_service
from utils.dependencies import get_db

router = APIRouter()


# ---------------------------------------------------------------------------
# Dependency wiring helpers
# ---------------------------------------------------------------------------

def _get_service(db: AsyncSession = Depends(get_db)) -> AuthService:
    return get_auth_service(db)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "/register",
    response_model=APIResponse[UserResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    description=(
        "Creates a citizen, officer, or admin account. "
        "The password is hashed using bcrypt and never stored in plain text. "
        "Returns the new user's public profile (no password hash)."
    ),
)
async def register(
    payload: RegisterRequest,
    service: AuthService = Depends(_get_service),
) -> APIResponse[UserResponse]:
    """
    Register a new user.

    - **name**: Full display name (2–128 characters)
    - **email**: Unique login identifier
    - **password**: Minimum 8 characters, must not be digits-only
    - **role**: citizen | officer | admin (defaults to citizen)
    """
    user = await service.register(payload)
    return ok("Account created successfully.", user)


@router.post(
    "/login",
    response_model=APIResponse[LoginResponse],
    status_code=status.HTTP_200_OK,
    summary="Authenticate and receive a JWT",
    description=(
        "Validates the e-mail and password, then returns a signed JWT access token "
        "and the authenticated user's public profile."
    ),
)
async def login(
    payload: LoginRequest,
    service: AuthService = Depends(_get_service),
) -> APIResponse[LoginResponse]:
    """
    Login with e-mail and password.

    Returns:
        - **access_token**: Bearer JWT to include in subsequent requests
        - **token_type**: Always `bearer`
        - **user**: Authenticated user's public profile
    """
    token, user = await service.login(payload.email, payload.password)
    return ok(
        "Login successful.",
        LoginResponse(access_token=token, token_type="bearer", user=user),
    )
