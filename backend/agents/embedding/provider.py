# =============================================================================
# agents.embedding.provider — Abstract embedding provider interface
# =============================================================================
# Defines the contract any embedding backend must fulfil.
# Concrete implementations:
#   - GeminiProvider  — gemini-embedding-001 via google-genai SDK
# =============================================================================

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class EmbeddingProvider(ABC):
    """
    Abstract interface for a text embedding backend.

    The EmbeddingService calls ``encode()`` for single-item embedding
    and ``encode_many()`` for batch embedding.

    Concrete implementations:
        - GeminiProvider  — gemini-embedding-001 via Google GenAI SDK
    """

    # -----------------------------------------------------------------------
    # Required methods
    # -----------------------------------------------------------------------

    @abstractmethod
    async def encode(self, text: str) -> list[float]:
        """
        Generate a dense embedding vector for the given text.

        Text is normalized (whitespace collapsed, stripped) before hashing
        and encoding.

        Args:
            text: Plain-text complaint input to embed.

        Returns:
            Embedding vector as a list of floats.

        Raises:
            EmptyTextError:       Text is empty or whitespace-only.
            APIError:             Upstream embedding API call failed.
            TimeoutError:         API request timed out.
            InvalidResponseError: API response cannot be parsed.
        """
        ...

    @abstractmethod
    async def encode_many(self, texts: list[str]) -> list[list[float] | Exception]:
        """
        Generate embeddings for a batch of texts.

        Implements partial-failure semantics: each element in the returned
        list is either a ``list[float]`` (success) or an ``Exception``
        (failure for that item). Order is preserved.

        Args:
            texts: List of plain-text strings to embed.

        Returns:
            List of the same length as ``texts``.
            Each element is either a vector or an exception.
        """
        ...

    # -----------------------------------------------------------------------
    # Optional overrides
    # -----------------------------------------------------------------------

    @property
    def model_name(self) -> str:
        """Human-readable model identifier (used in logs)."""
        return self.__class__.__name__

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Output vector dimension for this model."""
        ...

    @property
    def cache_size(self) -> int:
        """Current number of items in the provider's embedding cache (0 if no cache)."""
        return 0

    async def health_check(self) -> bool:
        """
        Liveness probe for the embedding backend.

        Returns True if the backend is reachable, False otherwise.
        Does NOT raise — callers should treat False as degraded.
        """
        return True
