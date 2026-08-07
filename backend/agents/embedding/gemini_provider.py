# =============================================================================
# agents.embedding.gemini_provider — Google Gemini Embedding API provider
# =============================================================================
# Uses google-genai SDK to call gemini-embedding-001.
# All I/O is async; the SDK call is wrapped in asyncio.to_thread() because
# the google-genai client is synchronous.
#
# gemini-embedding-001 output dimension: 3072
# Task type: RETRIEVAL_DOCUMENT (best for civic complaint text retrieval)
# =============================================================================

from __future__ import annotations

import asyncio
from typing import Any

import httpx
from loguru import logger

from agents.embedding.exceptions import (
    APIError,
    InvalidResponseError,
    TimeoutError,
)
from agents.embedding.provider import EmbeddingProvider

_MODEL = "gemini-embedding-001"
_GEMINI_DIMENSION = 3072
_TASK_TYPE = "RETRIEVAL_DOCUMENT"


class GeminiProvider(EmbeddingProvider):
    """
    Embedding provider backed by Google Gemini Embedding API
    (``gemini-embedding-001``).

    The google-genai SDK is synchronous, so all network calls are dispatched
    via ``asyncio.to_thread()`` to avoid blocking the async event loop.

    Errors are mapped to domain exceptions:
        - Network / auth / quota failure → APIError (502)
        - Request timeout              → TimeoutError (504)
        - Malformed / empty response   → InvalidResponseError (502)

    Usage::

        provider = GeminiProvider(api_key="AIza...", timeout=10.0)
        vector = await provider.encode(
            "Large pothole near CBIT Main Gate causing bike accidents."
        )
    """

    def __init__(
        self,
        api_key: str,
        timeout: float = 30.0,
        model: str = _MODEL,
    ) -> None:
        if not api_key:
            raise ValueError("GEMINI_API_KEY must not be empty.")
        self._api_key = api_key
        self._timeout = timeout
        self._model = model
        logger.info(
            "[GeminiProvider] Initialised — model={model}, timeout={t}s",
            model=self._model,
            t=self._timeout,
        )

    # -----------------------------------------------------------------------
    # EmbeddingProvider contract
    # -----------------------------------------------------------------------

    @property
    def model_name(self) -> str:
        return self._model

    @property
    def dimension(self) -> int:
        return _GEMINI_DIMENSION

    async def encode(self, text: str) -> list[float]:
        """
        Call the Gemini Embedding API and return the 3072-dim vector.

        Args:
            text: Plain complaint text to embed.

        Returns:
            list[float] of length 3072.

        Raises:
            TimeoutError:         Request exceeded ``self._timeout`` seconds.
            APIError:             API returned an error (auth, quota, network).
            InvalidResponseError: Response body missing or malformed.
        """
        logger.debug(
            "[GeminiProvider] Calling embed — model={model}, chars={chars}",
            model=self._model,
            chars=len(text),
        )

        try:
            vector = await asyncio.wait_for(
                asyncio.to_thread(self._embed_sync, text),
                timeout=self._timeout,
            )
        except asyncio.TimeoutError as exc:
            logger.error(
                "[GeminiProvider] Timeout after {t}s", t=self._timeout
            )
            raise TimeoutError(timeout_s=self._timeout) from exc
        except (APIError, InvalidResponseError):
            raise
        except Exception as exc:
            logger.error(
                "[GeminiProvider] Unexpected error: {err}", err=str(exc)
            )
            raise APIError(detail=str(exc)) from exc

        logger.debug(
            "[GeminiProvider] Success — dim={dim}", dim=len(vector)
        )
        return vector

    async def health_check(self) -> bool:
        """Probe reachability with a minimal embedding call."""
        try:
            await self.encode("ping")
            return True
        except Exception:
            return False

    # -----------------------------------------------------------------------
    # Synchronous inner call (runs in thread pool)
    # -----------------------------------------------------------------------

    def _embed_sync(self, text: str) -> list[float]:
        """
        Synchronous Gemini API call — always run via asyncio.to_thread().

        Raises:
            APIError:             On any google-genai or HTTP exception.
            InvalidResponseError: If the response lacks an embedding field.
        """
        try:
            import google.generativeai as genai  # type: ignore[import]
        except ImportError as exc:
            raise APIError(
                detail="google-generativeai is not installed. "
                       "Run: pip install google-generativeai"
            ) from exc

        try:
            genai.configure(api_key=self._api_key)
            result = genai.embed_content(
                model=self._model,
                content=text,
                task_type=_TASK_TYPE,
            )
        except Exception as exc:
            # Covers: API key invalid, quota exceeded, network errors
            logger.error(
                "[GeminiProvider] API error: {err}", err=str(exc)
            )
            raise APIError(detail=str(exc)) from exc

        # --- Parse and validate response ---
        return self._parse_response(result)

    def _parse_response(self, result: Any) -> list[float]:
        """
        Extract the embedding vector from the genai response object.

        The google-genai SDK returns an object with an ``embedding`` key
        containing a list of floats.

        Raises:
            InvalidResponseError: If the embedding field is absent or wrong type.
        """
        # SDK returns a dict-like object: result["embedding"]
        embedding: list[float] | None = None

        if isinstance(result, dict):
            embedding = result.get("embedding")
        elif hasattr(result, "embedding"):
            embedding = result.embedding
        else:
            raise InvalidResponseError(
                detail=f"Unexpected response type: {type(result).__name__}"
            )

        if embedding is None:
            raise InvalidResponseError(
                detail="Response missing 'embedding' field."
            )

        if not isinstance(embedding, (list, tuple)) or len(embedding) == 0:
            raise InvalidResponseError(
                detail=f"Embedding field is not a non-empty list: {type(embedding).__name__}"
            )

        # Coerce to list[float] and validate dimension
        vector = [float(v) for v in embedding]

        if len(vector) != _GEMINI_DIMENSION:
            logger.warning(
                "[GeminiProvider] Unexpected dimension: expected={exp}, got={got}",
                exp=_GEMINI_DIMENSION,
                got=len(vector),
            )
            # Accept non-3072 vectors gracefully — log a warning but don't reject.
            # The model may return different dimensions for different API versions.

        return vector
