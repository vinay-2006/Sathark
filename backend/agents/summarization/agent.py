"""Summarization Agent implementation for the Sathark platform."""

import asyncio
import os
from datetime import datetime, timezone
from typing import Optional

from .schemas import SummarizationInput, SummarizationOutput
from .prompts import build_summarization_prompt
from .providers import LLMProvider
from .groq_provider import GroqProvider
from .stub_providers import StubLLMProvider
from .exceptions import ValidationError, ProviderError, SummarizationError


def enforce_word_count(text: str, max_words: int = 120) -> str:
    """Enforces maximum word count constraint, truncating cleanly at sentence boundary if exceeded."""
    words = text.strip().split()
    if len(words) <= max_words:
        return text.strip()

    truncated_words = words[:max_words]
    truncated_text = " ".join(truncated_words)

    last_punct = max(
        truncated_text.rfind("."),
        truncated_text.rfind("!"),
        truncated_text.rfind("?"),
    )

    if last_punct > 0:
        return truncated_text[: last_punct + 1]

    return truncated_text.strip() + "..."


class SummarizationAgent:
    """Agent that generates concise incident summaries for government officers."""

    def __init__(
        self,
        provider: Optional[LLMProvider] = None,
        max_retries: int = 3,
        backoff_base_seconds: float = 1.0,
    ) -> None:
        """Initialize the Summarization Agent.

        Args:
            provider: LLMProvider instance. If None, auto-selects GroqProvider if GROQ_API_KEY set,
                      otherwise defaults to StubLLMProvider.
            max_retries: Maximum API call retry attempts (default: 3).
            backoff_base_seconds: Base multiplier for exponential backoff (1s, 2s, 4s...).
        """
        if provider is not None:
            self.provider = provider
        elif os.getenv("GROQ_API_KEY"):
            self.provider = GroqProvider()
        else:
            self.provider = StubLLMProvider()

        self.max_retries = max_retries
        self.backoff_base_seconds = backoff_base_seconds

    async def summarize(
        self,
        input_data: SummarizationInput,
        previous_summary: Optional[str] = None,
    ) -> SummarizationOutput:
        """Executes summarization pipeline for a given incident lifecycle event.

        Args:
            input_data: Validated SummarizationInput payload.
            previous_summary: Optional previous summary for fallback if retries fail.

        Returns:
            SummarizationOutput containing generated summary and metadata.

        Raises:
            ValidationError: If input fails schema checks.
            SummarizationError: If generation fails and no fallback summary exists.
        """
        # Step 1: Input Validation
        if not isinstance(input_data, SummarizationInput):
            try:
                input_data = SummarizationInput.model_validate(input_data)
            except Exception as err:
                raise ValidationError(f"Invalid SummarizationInput schema: {err}")

        # Step 2: Build Prompt
        try:
            system_prompt, user_prompt = build_summarization_prompt(input_data)
        except Exception as err:
            raise ValidationError(f"Failed to build summarization prompt: {err}")

        # Step 3: Call Provider with Retry (up to 3 times with exponential backoff)
        raw_summary: Optional[str] = None
        last_exception: Optional[Exception] = None

        for attempt in range(1, self.max_retries + 1):
            try:
                raw_summary = await self.provider.generate_summary(system_prompt, user_prompt)
                if raw_summary and raw_summary.strip():
                    break
            except ProviderError as err:
                last_exception = err
                if attempt < self.max_retries:
                    sleep_time = self.backoff_base_seconds * (2 ** (attempt - 1))
                    await asyncio.sleep(sleep_time)
            except Exception as err:
                last_exception = err
                if attempt < self.max_retries:
                    sleep_time = self.backoff_base_seconds * (2 ** (attempt - 1))
                    await asyncio.sleep(sleep_time)

        # Step 4: Fallback & Recovery
        if not raw_summary or not raw_summary.strip():
            if previous_summary and previous_summary.strip():
                return SummarizationOutput(
                    summary=previous_summary.strip(),
                    generated_at=datetime.now(timezone.utc).isoformat(),
                    incident_id=input_data.incident_id,
                    trigger=input_data.trigger,
                )
            raise SummarizationError(
                f"Summarization failed after {self.max_retries} attempts: {last_exception}",
                details={"incident_id": input_data.incident_id, "trigger": input_data.trigger},
            )

        # Step 5: Post-process Output (Enforce <= 120 words)
        final_summary = enforce_word_count(raw_summary, max_words=120)

        # Step 6: Construct Output
        return SummarizationOutput(
            summary=final_summary,
            generated_at=datetime.now(timezone.utc).isoformat(),
            incident_id=input_data.incident_id,
            trigger=input_data.trigger,
        )
