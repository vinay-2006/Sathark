# =============================================================================
# agents.nlp.groq_provider — Groq LLM provider
# =============================================================================
# Performs Groq inference with forced JSON output.
# =============================================================================

from __future__ import annotations

from groq import AsyncGroq
from loguru import logger

from agents.nlp.exceptions import GroqInferenceError
from agents.nlp.providers import LLMProvider
from config import get_settings


class GroqProvider(LLMProvider):
    """
    Concrete LLM provider backed by Groq Cloud.

    Uses JSON output mode so the model response is parseable JSON.
    """

    def __init__(self) -> None:
        settings = get_settings()

        self._client = AsyncGroq(
            api_key=settings.groq_api_key,
            timeout=settings.groq_timeout,
            max_retries=settings.groq_max_retries,
        )

        self._model = settings.groq_model
        self._max_tokens = settings.groq_max_tokens

        logger.info(
            "[GroqProvider] Initialised — model={model}, timeout={timeout}s",
            model=self._model,
            timeout=settings.groq_timeout,
        )

    async def infer(self, system_prompt: str, user_message: str) -> str:
        """
        Send one inference request to Groq.

        Returns:
            Raw JSON response from the model.

        Raises:
            GroqInferenceError: If the Groq API request fails.
        """

        logger.debug(
            "[GroqProvider] Sending inference — model={model}, "
            "system_chars={system_chars}, user_chars={user_chars}",
            model=self._model,
            system_chars=len(system_prompt),
            user_chars=len(user_message),
        )

        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt,
                    },
                    {
                        "role": "user",
                        "content": user_message,
                    },
                ],
                response_format={"type": "json_object"},
                temperature=0,
                max_tokens=self._max_tokens,
            )

        except Exception as exc:
            logger.error(
                "[GroqProvider] API call failed: {error}",
                error=str(exc),
            )
            raise GroqInferenceError(detail=str(exc)) from exc

        content = response.choices[0].message.content or ""

        finish_reason = response.choices[0].finish_reason

        logger.debug(
            "[GroqProvider] Response received — chars={chars}, "
            "finish_reason={finish_reason}, usage={usage}",
            chars=len(content),
            finish_reason=finish_reason,
            usage=response.usage,
        )

        if not content:
            raise GroqInferenceError(
                detail="Groq returned an empty response"
            )

        return content

    async def health_check(self) -> bool:
        """Verify that the configured Groq model is reachable."""

        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {
                        "role": "user",
                        "content": (
                            'Return a JSON object with one field: '
                            '{"status":"ok"}'
                        ),
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0,
                max_tokens=32,
            )

            return bool(
                response.choices
                and response.choices[0].message.content
            )

        except Exception as exc:
            logger.warning(
                "[GroqProvider] Health check failed: {error}",
                error=str(exc),
            )
            return False