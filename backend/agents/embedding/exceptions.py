# =============================================================================
# agents.embedding.exceptions — Embedding Agent domain exceptions
# =============================================================================

from __future__ import annotations

from utils.exceptions import AgentProcessingError

_AGENT = "EmbeddingAgent"


class EmbeddingError(AgentProcessingError):
    """Base exception for all Embedding Agent failures."""

    def __init__(self, detail: str = "") -> None:
        super().__init__(agent_name=_AGENT, detail=detail)


class ModelLoadError(EmbeddingError):
    """Raised when the BGE-M3 model cannot be loaded from disk."""

    def __init__(self, model_name: str, reason: str = "") -> None:
        super().__init__(
            detail=f"Failed to load model '{model_name}'. {reason}".strip()
        )
        self.status_code = 503


class InferenceError(EmbeddingError):
    """Raised when the model fails to generate an embedding."""

    def __init__(self, detail: str = "") -> None:
        super().__init__(
            detail=f"Embedding inference failed. {detail}".strip()
        )
        self.status_code = 500


class DatabaseError(EmbeddingError):
    """Raised when the embedding cannot be persisted to the database."""

    def __init__(self, detail: str = "") -> None:
        super().__init__(
            detail=f"Failed to persist embedding. {detail}".strip()
        )
        self.status_code = 500


class EmptyTextError(EmbeddingError):
    """Raised when the input text is empty or whitespace-only."""

    def __init__(self) -> None:
        super().__init__(detail="Input text is empty or missing.")
        self.status_code = 400
