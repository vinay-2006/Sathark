"""Summarization Agent Exception Hierarchy."""


class SummarizationError(Exception):
    """Base exception for all summarization agent errors."""

    def __init__(self, message: str, details: dict | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class ValidationError(SummarizationError):
    """Raised when input validation or schema checks fail."""

    pass


class ProviderError(SummarizationError):
    """Raised when the LLM provider fails or returns invalid responses."""

    pass
