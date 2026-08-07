# =============================================================================
# agents.embedding.provider — Abstract embedding provider interface
# =============================================================================
# Defines the contract any embedding backend must fulfil.
# Concrete implementations:
#   - GeminiProvider  — gemini-embedding-001 via google-genai SDK
# =============================================================================

from __future__ import annotations

from abc import ABC, abstractmethod


class EmbeddingProvider(ABC):
    """
    Abstract interface for a text embedding backend.

    The EmbeddingService calls ``encode()`` with a plain-text string
    and receives a float vector back.

    Concrete implementations:
        - GeminiProvider  — gemini-embedding-001 via Google GenAI SDK
    """

    @abstractmethod
    async def encode(self, text: str) -> list[float]:
        """
        Generate a dense embedding vector for the given text.

        Args:
            text: Plain-text input to embed.

        Returns:
            Embedding vector as a list of floats.

        Raises:
            APIError:             If the upstream embedding API call fails.
            TimeoutError:         If the API request times out.
            InvalidResponseError: If the API response cannot be parsed.
        """
        ...

    @property
    def model_name(self) -> str:
        """Human-readable model identifier (used in logs)."""
        return self.__class__.__name__

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Output vector dimension for this model."""
        ...

    async def health_check(self) -> bool:
        """Optional liveness probe for the embedding backend."""
        return True
