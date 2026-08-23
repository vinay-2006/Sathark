"""Groq LLM Provider implementation for the Summarization Agent."""

import os
import httpx
from typing import Optional

from .providers import LLMProvider
from .exceptions import ProviderError

from dotenv import load_dotenv

load_dotenv()


class GroqProvider(LLMProvider):
    """Production LLM Provider using Groq's LPU inference engine with Llama-3.1-8B-Instant."""

    DEFAULT_MODEL = "llama-3.1-8b-instant"
    DEFAULT_TEMPERATURE = 0.1
    DEFAULT_TOP_P = 0.9
    DEFAULT_MAX_TOKENS = 500
    GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = DEFAULT_MODEL,
        temperature: float = DEFAULT_TEMPERATURE,
        top_p: float = DEFAULT_TOP_P,
        max_tokens: int = DEFAULT_MAX_TOKENS,
        timeout_seconds: float = 10.0,
    ) -> None:
        """Initialize the Groq Provider.

        Args:
            api_key: Groq API key. If None, reads GROQ_API_KEY environment variable.
            model: Model identifier. Defaults to 'llama-3.1-8b-instant'.
            temperature: Sampling temperature (0.1 for high factual fidelity).
            top_p: Nucleus sampling parameter.
            max_tokens: Maximum tokens in generated completion.
            timeout_seconds: HTTP request timeout in seconds.
        """
        self.api_key = api_key or os.getenv("GROQ_API_KEY", "")
        self.model = model
        self.temperature = temperature
        self.top_p = top_p
        self.max_tokens = max_tokens
        self.timeout_seconds = timeout_seconds

    async def generate_summary(self, system_prompt: str, user_prompt: str) -> str:
        """Generates a summary via Groq API.

        Raises:
            ProviderError: If API key is missing or HTTP call fails.
        """
        if not self.api_key:
            raise ProviderError("Groq API key is missing. Set GROQ_API_KEY environment variable.")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.temperature,
            "top_p": self.top_p,
            "max_tokens": self.max_tokens,
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                response = await client.post(self.GROQ_API_URL, headers=headers, json=payload)

                if response.status_code == 429:
                    retry_after = response.headers.get("retry-after", "1")
                    raise ProviderError(
                        f"Groq API rate limit exceeded (429). Retry after {retry_after}s.",
                        details={"status_code": 429, "retry_after": retry_after},
                    )

                if response.status_code != 200:
                    raise ProviderError(
                        f"Groq API error ({response.status_code}): {response.text}",
                        details={"status_code": response.status_code, "body": response.text},
                    )

                data = response.json()
                choices = data.get("choices", [])
                if not choices or not choices[0].get("message", {}).get("content"):
                    raise ProviderError("Groq API returned an empty completion response.")

                summary_text = choices[0]["message"]["content"].strip()
                return summary_text

        except httpx.TimeoutException as err:
            raise ProviderError(f"Groq API request timed out after {self.timeout_seconds}s: {err}")
        except httpx.RequestError as err:
            raise ProviderError(f"Groq API request network error: {err}")
        except Exception as err:
            if isinstance(err, ProviderError):
                raise err
            raise ProviderError(f"Unexpected error calling Groq API: {err}")
