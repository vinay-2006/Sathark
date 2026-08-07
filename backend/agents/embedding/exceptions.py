# =============================================================================
# agents.embedding.exceptions — Embedding Agent domain exceptions
# =============================================================================
# Error hierarchy:
#
#   EmbeddingError          — base
#   ├── EmptyTextError      — 400  empty or whitespace input
#   ├── APIError            — 502  Gemini API call failed (network / auth / quota)
#   ├── TimeoutError        — 504  Gemini API did not respond in time
#   ├── InvalidResponseError — 502  API returned a non-vector or malformed body
#   └── DatabaseError       — 500  PostgreSQL insert / commit failed
# =============================================================================

from __future__ import annotations

from utils.exceptions import AgentProcessingError

_AGENT = "EmbeddingAgent"


class EmbeddingError(AgentProcessingError):
    """Base exception for all Embedding Agent failures."""

    def __init__(self, detail: str = "") -> None:
        super().__init__(agent_name=_AGENT, detail=detail)


class EmptyTextError(EmbeddingError):
    """Raised when the input text is empty or whitespace-only."""

    def __init__(self) -> None:
        super().__init__(detail="Input text is empty or missing.")
        self.status_code = 400


class TextTooLongError(EmbeddingError):
    """Raised when the input text exceeds the configured maximum length."""

    def __init__(self, length: int, max_length: int) -> None:
        super().__init__(
            detail=f"Input text too long: {length} chars (max {max_length})."
        )
        self.status_code = 400


class APIError(EmbeddingError):
    """
    Raised when the Gemini Embedding API call fails.

    Covers: authentication errors, quota exceeded, network errors,
    HTTP 4xx/5xx responses from the Google API.
    """

    def __init__(self, detail: str = "") -> None:
        super().__init__(
            detail=f"Gemini Embedding API call failed. {detail}".strip()
        )
        self.status_code = 502


class TimeoutError(EmbeddingError):
    """Raised when the Gemini API does not respond within the configured timeout."""

    def __init__(self, timeout_s: float | None = None) -> None:
        suffix = f" (timeout={timeout_s}s)" if timeout_s is not None else ""
        super().__init__(
            detail=f"Gemini Embedding API request timed out{suffix}."
        )
        self.status_code = 504


class InvalidResponseError(EmbeddingError):
    """
    Raised when the Gemini API responds successfully but the body is
    malformed, missing the embedding field, or contains the wrong dimension.
    """

    def __init__(self, detail: str = "") -> None:
        super().__init__(
            detail=f"Invalid response from Gemini Embedding API. {detail}".strip()
        )
        self.status_code = 502


class DatabaseError(EmbeddingError):
    """Raised when the embedding cannot be persisted to the database."""

    def __init__(self, detail: str = "") -> None:
        super().__init__(
            detail=f"Failed to persist embedding. {detail}".strip()
        )
        self.status_code = 500
