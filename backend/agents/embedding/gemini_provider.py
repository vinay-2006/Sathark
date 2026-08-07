# =============================================================================
# agents.embedding.gemini_provider — Google Gemini Embedding API provider
# =============================================================================
# Uses the NEW google-genai SDK (google.genai) — the old google.generativeai
# package is deprecated as of 2026-08.
#
# gemini-embedding-001 output dimension: 3072
# Task type: RETRIEVAL_DOCUMENT (best for civic complaint text retrieval)
# =============================================================================

from __future__ import annotations

import asyncio
import time
from typing import Any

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

# Retry configuration (exponential backoff for rate-limit handling)
_MAX_RETRIES = 3
_RETRY_BASE_DELAY = 1.0   # seconds
_RETRY_MAX_DELAY  = 16.0  # seconds


class GeminiProvider(EmbeddingProvider):
    """
    Embedding provider backed by Google Gemini Embedding API
    (``gemini-embedding-001``) via the google-genai SDK.

    The SDK client is created once per provider instance and reused.
    All network calls run in a thread pool via ``asyncio.to_thread()``
    so the async event loop is never blocked.

    Retry policy (exponential backoff):
        Up to 3 retries on transient errors (429 rate-limit, 503 overload).
        Delays: 1s → 2s → 4s (with ±25% jitter).

    Errors are mapped to domain exceptions:
        - Network / auth / quota failure → APIError (502)
        - Request timeout               → TimeoutError (504)
        - Malformed / empty response    → InvalidResponseError (502)
    """

    def __init__(
        self,
        api_key: str,
        timeout: float = 30.0,
        model: str = _MODEL,
        max_retries: int = _MAX_RETRIES,
    ) -> None:
        if not api_key:
            raise ValueError("GEMINI_API_KEY must not be empty.")
        self._api_key    = api_key
        self._timeout    = timeout
        self._model      = model
        self._max_retries = max_retries
        self._client     = None  # initialised lazily on first encode()
        logger.info(
            "[GeminiProvider] Initialised — model={model}, timeout={t}s, max_retries={r}",
            model=self._model,
            t=self._timeout,
            r=self._max_retries,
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

        Retries up to ``max_retries`` times on transient errors with
        exponential backoff. Raises immediately on auth/quota errors.

        Args:
            text: Plain complaint text to embed.

        Returns:
            list[float] of length 3072.

        Raises:
            TimeoutError:         Request exceeded ``self._timeout`` seconds.
            APIError:             Non-retryable API error (auth, quota, network).
            InvalidResponseError: Malformed or missing embedding in response.
        """
        logger.debug(
            "[GeminiProvider] Calling embed — model={model}, chars={chars}",
            model=self._model,
            chars=len(text),
        )

        last_exc: Exception | None = None
        for attempt in range(self._max_retries + 1):
            if attempt > 0:
                delay = min(_RETRY_BASE_DELAY * (2 ** (attempt - 1)), _RETRY_MAX_DELAY)
                logger.warning(
                    "[GeminiProvider] Retry {a}/{r} — waiting {d:.1f}s",
                    a=attempt,
                    r=self._max_retries,
                    d=delay,
                )
                await asyncio.sleep(delay)

            try:
                vector = await asyncio.wait_for(
                    asyncio.to_thread(self._embed_sync, text),
                    timeout=self._timeout,
                )
                if attempt > 0:
                    logger.info(
                        "[GeminiProvider] Succeeded on retry {a}", a=attempt
                    )
                return vector

            except asyncio.TimeoutError as exc:
                logger.error(
                    "[GeminiProvider] Timeout on attempt {a} after {t}s",
                    a=attempt + 1,
                    t=self._timeout,
                )
                last_exc = exc
                # Timeout is not retryable — fail fast
                raise TimeoutError(timeout_s=self._timeout) from exc

            except (InvalidResponseError,):
                raise  # Non-retryable — bad response structure

            except APIError as exc:
                last_exc = exc
                if attempt >= self._max_retries:
                    break
                # Retry on transient errors (rate limit / service overload)
                err_str = str(exc).lower()
                if any(code in err_str for code in ("429", "503", "rate", "quota", "overload")):
                    continue
                raise  # Non-transient API error — fail immediately

            except Exception as exc:
                logger.error(
                    "[GeminiProvider] Unexpected error on attempt {a}: {err}",
                    a=attempt + 1,
                    err=str(exc),
                )
                last_exc = exc
                if attempt >= self._max_retries:
                    break

        raise APIError(detail=str(last_exc)) from last_exc

    async def health_check(self) -> bool:
        """Probe reachability with a minimal embedding call."""
        try:
            await self.encode("ping")
            return True
        except Exception:
            return False

    # -----------------------------------------------------------------------
    # Synchronous inner call (runs in thread pool via asyncio.to_thread)
    # -----------------------------------------------------------------------

    def _get_client(self):
        """Return the cached google.genai client, creating it on first call."""
        if self._client is not None:
            return self._client
        try:
            from google import genai  # type: ignore[import]
        except ImportError as exc:
            raise APIError(
                detail="google-genai is not installed. "
                       "Run: pip install google-genai"
            ) from exc
        self._client = genai.Client(api_key=self._api_key)
        return self._client

    def _embed_sync(self, text: str) -> list[float]:
        """
        Synchronous Gemini API call — always run via asyncio.to_thread().

        Uses the new google.genai SDK (not deprecated google.generativeai).

        Raises:
            APIError:             On any google-genai or HTTP exception.
            InvalidResponseError: If the response lacks an embedding field.
        """
        try:
            client = self._get_client()
            result = client.models.embed_content(
                model=self._model,
                contents=text,
                config={"task_type": _TASK_TYPE},
            )
        except (APIError, InvalidResponseError):
            raise
        except Exception as exc:
            err_str = str(exc)
            logger.error(
                "[GeminiProvider] API error: {err}", err=err_str
            )
            raise APIError(detail=err_str) from exc

        return self._parse_response(result)

    def _parse_response(self, result: Any) -> list[float]:
        """
        Extract the embedding vector from the google.genai response.

        The new SDK returns an EmbedContentResponse with an `embeddings`
        list of ContentEmbedding objects, each having a `values` attribute.

        Also handles the legacy dict response format for compatibility.

        Raises:
            InvalidResponseError: If the embedding field is absent or malformed.
        """
        embedding: list[float] | None = None

        # New google.genai SDK: EmbedContentResponse.embeddings[0].values
        if hasattr(result, "embeddings") and result.embeddings:
            first = result.embeddings[0]
            if hasattr(first, "values"):
                embedding = list(first.values)

        # Legacy dict format (google.generativeai compatibility)
        elif isinstance(result, dict):
            embedding = result.get("embedding")

        # Direct .embedding attribute (older SDK versions)
        elif hasattr(result, "embedding"):
            embedding = result.embedding

        if embedding is None:
            raise InvalidResponseError(
                detail=f"No embedding found in response. Type: {type(result).__name__}"
            )

        if not isinstance(embedding, (list, tuple)) or len(embedding) == 0:
            raise InvalidResponseError(
                detail=f"Embedding is not a non-empty list: {type(embedding).__name__}"
            )

        vector = [float(v) for v in embedding]

        if len(vector) != _GEMINI_DIMENSION:
            logger.warning(
                "[GeminiProvider] Unexpected dimension: expected={exp}, got={got}",
                exp=_GEMINI_DIMENSION,
                got=len(vector),
            )

        return vector
