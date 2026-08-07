# =============================================================================
# agents.embedding — Embedding Agent package
# =============================================================================

from agents.embedding.exceptions import (
    APIError,
    DatabaseError,
    EmbeddingError,
    EmptyTextError,
    InvalidResponseError,
    TimeoutError,
)
from agents.embedding.gemini_provider import GeminiProvider
from agents.embedding.provider import EmbeddingProvider
from agents.embedding.schemas import (
    GEMINI_EMBEDDING_DIMENSION,
    EmbeddingInput,
    EmbeddingResult,
)

__all__ = [
    # Provider interface + concrete
    "EmbeddingProvider",
    "GeminiProvider",
    # Schemas
    "EmbeddingInput",
    "EmbeddingResult",
    "GEMINI_EMBEDDING_DIMENSION",
    # Exceptions
    "EmbeddingError",
    "APIError",
    "TimeoutError",
    "InvalidResponseError",
    "DatabaseError",
    "EmptyTextError",
]
