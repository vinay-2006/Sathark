# =============================================================================
# agents.nlp.groq_provider — Groq Llama-3.1-8B-Instant provider
# =============================================================================
# Performs exactly ONE inference call to Groq with forced JSON output.
# =============================================================================

from __future__ import annotations

from groq import AsyncGroq
from loguru import logger

from agents.nlp.exceptions import GroqInferenceError
from agents.nlp.providers import LLMProvider
from config import get_settings

# Model identifier — Groq's hosted Llama-3.1-8B-Instant
_MODEL = "llama-3.1-8b-instant"


class GroqProvider(LLMProvider):
    """
    Concrete LLM provider backed by Groq Cloud.

    Uses ``response_format={"type": "json_object"}`` to force
    the model to return valid JSON.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._client = AsyncGroq(
            api_key=settings.groq_api_key,
            timeout=settings.groq_timeout,
            max_retries=settings.groq_max_retries,
        )
        logger.info(
            "[GroqProvider] Initialised — model={model}, timeout={t}s",
            model=_MODEL,
            t=settings.groq_timeout,
        )

    async def infer(self, system_prompt: str, user_message: str) -> str:
        """
        Send a single chat completion request to Groq Llama-3.1-8B-Instant.

        Forces JSON output mode so the model response is parseable JSON.

        Returns:
            Raw JSON string from the model.

        Raises:
            GroqInferenceError: On any API or network failure.
        """
        logger.debug(
            "[GroqProvider] Sending inference — model={model}, "
            "system_chars={sc}, user_chars={uc}",
            model=_MODEL,
            sc=len(system_prompt),
            uc=len(user_message),
        )

        try:
            response = await self._client.chat.completions.create(
                model=_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
                max_tokens=512,
            )
        except Exception as exc:
            logger.error(
                "[GroqProvider] API call failed: {err}",
                err=str(exc),
            )
            raise GroqInferenceError(detail=str(exc)) from exc

        content = response.choices[0].message.content or ""

        logger.debug(
            "[GroqProvider] Response received — chars={chars}, "
            "usage={usage}",
            chars=len(content),
            usage=response.usage,
        )

        return content

    async def health_check(self) -> bool:
        """Verify the Groq API is reachable with a minimal request."""
        try:
            await self._client.chat.completions.create(
                model=_MODEL,
                messages=[{"role": "user", "content": "ping"}],
                max_tokens=4,
            )
            return True
        except Exception:
            return False
