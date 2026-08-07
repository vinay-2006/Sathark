# =============================================================================
# services.auth_service — Authentication business logic
# =============================================================================
# Orchestrates registration and login flows.
# No HTTP logic lives here — all imports are from services / utils.
# =============================================================================

from __future__ import annotations

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from schemas.auth import RegisterRequest
from schemas.user import UserResponse
from services.user_service import UserService
from utils.exceptions import AuthenticationError
from utils.security import create_access_token, verify_password


class AuthService:
    """
    Service responsible for authentication flows.

    Delegates persistence to ``UserService`` and cryptographic operations
    to ``utils.security``.
    """

    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._user_service = UserService(db)

    async def register(self, payload: RegisterRequest) -> UserResponse:
        """
        Register a new user account.

        Steps:
          1. Delegate to UserService.create_user() — raises UserAlreadyExistsError
             on duplicate e-mail.
          2. Return a sanitised UserResponse (no password hash).

        Args:
            payload: Validated ``RegisterRequest`` schema.

        Returns:
            ``UserResponse`` of the newly created user.
        """
        user = await self._user_service.create_user(
            name=payload.name,
            email=payload.email,
            password=payload.password,
            phone=payload.phone,
            role=payload.role,
        )
        logger.info("User registered id={} email={}", user.id, user.email)
        return UserResponse.model_validate(user)

    async def login(
        self,
        email: str,
        password: str,
    ) -> tuple[str, UserResponse]:
        """
        Authenticate a user by e-mail and password.

        Steps:
          1. Fetch user by e-mail (returns None on miss).
          2. Verify the bcrypt hash.
          3. Check account is active.
          4. Issue a signed JWT.
          5. Return (token, UserResponse) tuple.

        Raises:
            AuthenticationError: On invalid credentials or inactive account.

        Returns:
            Tuple of (access_token: str, user: UserResponse).
        """
        _generic_error = AuthenticationError("Incorrect e-mail or password.")

        user = await self._user_service.get_by_email(email)
        if user is None:
            # Perform a dummy hash comparison to prevent timing attacks
            verify_password("dummy", "$2b$12$dummyhashfortimingattackprevention00000000000")
            raise _generic_error

        if not verify_password(password, user.password_hash):
            raise _generic_error

        if not user.is_active:
            raise AuthenticationError("This account has been deactivated.")

        token = create_access_token(
            subject=str(user.id),
            extra_claims={"role": user.role, "email": user.email},
        )
        logger.info("User logged in id={} email={}", user.id, user.email)
        return token, UserResponse.model_validate(user)


# ---------------------------------------------------------------------------
# Dependency provider
# ---------------------------------------------------------------------------

def get_auth_service(db: AsyncSession) -> AuthService:
    """Return an AuthService bound to the current DB session."""
    return AuthService(db)
