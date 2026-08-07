# =============================================================================
# agents.embedding — Embedding Agent package
# =============================================================================

from agents.embedding.bge_provider import BGEProvider
from agents.embedding.exceptions import (
    DatabaseError,
    EmbeddingError,
    EmptyTextError,
    InferenceError,
    ModelLoadError,
)
from agents.embedding.provider import EmbeddingProvider
from agents.embedding.schemas import EmbeddingInput, EmbeddingResult

__all__ = [
    # Provider interface + concrete
    "EmbeddingProvider",
    "BGEProvider",
    # Schemas
    "EmbeddingInput",
    "EmbeddingResult",
    # Exceptions
    "EmbeddingError",
    "ModelLoadError",
    "InferenceError",
    "DatabaseError",
    "EmptyTextError",
]
