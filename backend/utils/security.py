# =============================================================================
# utils.security — Password hashing and JWT utilities
# =============================================================================
# All cryptographic operations are isolated here.  No other module should
# call passlib or python-jose directly — import from here instead.
#
# Dependencies (already in requirements.txt):
#   passlib[bcrypt]==1.7.4
#   python-jose[cryptography]==3.3.0
# =============================================================================

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
from jose import JWTError, jwt

from config.settings import get_settings


def hash_password(plain_password: str) -> str:
    """
    Return a bcrypt hash of *plain_password*.

    Never store or log the plain-text password after calling this.
    """
    pw_bytes = plain_password.encode("utf-8")
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pw_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Return True if *plain_password* matches the stored *hashed_password*.
    """
    pw_bytes = plain_password.encode("utf-8")
    try:
        hash_bytes = hashed_password.encode("utf-8")
        return bcrypt.checkpw(pw_bytes, hash_bytes)
    except Exception:
        return False



# ---------------------------------------------------------------------------
# JWT helpers
# ---------------------------------------------------------------------------

def create_access_token(
    subject: str,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """
    Issue a signed JWT access token.

    Args:
        subject:      Unique identifier stored in the ``sub`` claim
                      (typically the user's UUID as a string).
        extra_claims: Additional key-value pairs merged into the payload
                      (e.g. ``{"role": "officer"}``).

    Returns:
        A compact, URL-safe JWT string.
    """
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.access_token_expire_minutes)

    payload: dict[str, Any] = {
        "sub": subject,
        "iat": now,
        "exp": expire,
    }
    if extra_claims:
        # Disallow overriding reserved claims from caller side
        reserved = {"sub", "iat", "exp"}
        payload.update({k: v for k, v in extra_claims.items() if k not in reserved})

    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def verify_token(token: str) -> dict[str, Any]:
    """
    Decode and validate a JWT access token.

    Raises:
        ValueError: If the token is expired, malformed, or the signature is invalid.

    Returns:
        The decoded payload dictionary.
    """
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
        )
        return payload
    except JWTError as exc:
        raise ValueError(f"Token validation failed: {exc}") from exc


def decode_token(token: str) -> str:
    """
    Convenience wrapper: verify token and return the ``sub`` claim.

    Raises:
        ValueError: If the token is invalid or the ``sub`` claim is absent.

    Returns:
        The subject string (user UUID).
    """
    payload = verify_token(token)
    sub: str | None = payload.get("sub")
    if not sub:
        raise ValueError("Token is missing the required 'sub' claim.")
    return sub
