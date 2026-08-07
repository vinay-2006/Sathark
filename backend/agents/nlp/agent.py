# =============================================================================
# agents.nlp.agent — NLP Triage Agent
# =============================================================================
# Performs exactly ONE Groq Llama-3.1-8B-Instant inference to analyse a
# civic complaint and return structured triage output.
#
# Flow:
#   1. Receive description + category.
#   2. Load system prompt from prompts/templates/triage_prompt.md.
#   3. Send ONE request to Groq.
#   4. Parse JSON response.
#   5. Validate against TriageOutput schema.
#   6. Return validated JSON.
#
# Does NOT: duplicate detection, embeddings, CV, multiple LLM calls.
# =============================================================================

from __future__ import annotations

import json
import time
from typing import Any, Dict

from loguru import logger
from pydantic import ValidationError

from agents.base import BaseAgent
from agents.nlp.exceptions import (
    EmptyTextError,
    JSONParseError,
    TriageValidationError,
)
from agents.nlp.prompts import load_triage_prompt
from agents.nlp.providers import LLMProvider
from agents.nlp.schemas import TriageInput, TriageOutput


class NLPAgent(BaseAgent):
    """
    NLP Triage Agent — single Groq Llama-3.1-8B-Instant inference.

    Usage::

        from agents.nlp.groq_provider import GroqProvider

        agent = NLPAgent(provider=GroqProvider())
        result = await agent.triage(
            description="Huge pothole near CBIT Main Gate. Two bikes slipped.",
            category="Road",
        )
    """

    def __init__(self, provider: LLMProvider) -> None:
        self._provider = provider
        logger.info(
            "[{agent}] Initialised with provider={p}",
            agent=self.name,
            p=self._provider.provider_name,
        )

    # -----------------------------------------------------------------------
    # BaseAgent contract
    # -----------------------------------------------------------------------
    @property
    def name(self) -> str:
        return "NLPAgent"

    async def process(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        BaseAgent-compatible entry point.

        Extracts ``description`` and ``category`` from the payload dict
        and delegates to ``triage()``.
        """
        description = payload.get("description", "")
        category = payload.get("category", "")
        result = await self.triage(description=description, category=category)
        return result.model_dump()

    # -----------------------------------------------------------------------
    # Public API
    # -----------------------------------------------------------------------
    async def triage(self, description: str, category: str) -> TriageOutput:
        """
        Run the full triage pipeline.

        Steps:
            1. Validate input.
            2. Load system prompt from disk.
            3. Call Groq Llama-3.1-8B-Instant (one request).
            4. Parse JSON.
            5. Validate against TriageOutput schema.
            6. Return validated result.

        Args:
            description: Citizen complaint text.
            category:    Pre-selected complaint category.

        Returns:
            Validated TriageOutput.

        Raises:
            EmptyTextError:         If description is empty.
            PromptLoadError:        If the prompt file is missing.
            GroqInferenceError:     If the Groq API call fails.
            JSONParseError:         If LLM response is not valid JSON (500).
            TriageValidationError:  If parsed JSON fails validation (422).
        """
        start = time.monotonic()

        # --- Step 1: Validate input ---
        if not description or not description.strip():
            raise EmptyTextError()

        triage_input = TriageInput(description=description, category=category)
        logger.info(
            "[{agent}] Triage start — chars={chars}, category={cat}",
            agent=self.name,
            chars=len(triage_input.description),
            cat=triage_input.category,
        )

        # --- Step 2: Load system prompt from disk ---
        system_prompt = load_triage_prompt()
        logger.debug(
            "[{agent}] Prompt loaded — chars={chars}",
            agent=self.name,
            chars=len(system_prompt),
        )

        # --- Step 3: Build user message and call Groq ---
        user_message = (
            f"Category: {triage_input.category}\n\n"
            f"Complaint:\n{triage_input.description}"
        )

        raw_response = await self._provider.infer(
            system_prompt=system_prompt,
            user_message=user_message,
        )

        logger.debug(
            "[{agent}] Raw LLM response — chars={chars}",
            agent=self.name,
            chars=len(raw_response),
        )

        # --- Step 4: Parse JSON (with retry) ---
        parsed = self._try_parse_json(raw_response)

        if parsed is None:
            # Retry: strip markdown fences and try again
            stripped = self._strip_markdown_fences(raw_response)
            if stripped != raw_response:
                logger.warning(
                    "[{agent}] First parse failed — retrying after stripping markdown fences",
                    agent=self.name,
                )
                parsed = self._try_parse_json(stripped)

        if parsed is None:
            # Retry: call Groq once more with a corrective prompt
            logger.warning(
                "[{agent}] JSON parse failed — retrying with corrective prompt",
                agent=self.name,
            )
            corrective_message = (
                "Your previous response was not valid JSON. "
                "Return ONLY a valid JSON object with these exact fields: "
                "severity, entities, landmarks, keywords, summary. "
                "No markdown, no explanation.\n\n"
                f"Category: {triage_input.category}\n\n"
                f"Complaint:\n{triage_input.description}"
            )
            retry_response = await self._provider.infer(
                system_prompt=system_prompt,
                user_message=corrective_message,
            )
            logger.debug(
                "[{agent}] Retry response — chars={chars}",
                agent=self.name,
                chars=len(retry_response),
            )
            parsed = self._try_parse_json(retry_response)
            if parsed is None:
                parsed = self._try_parse_json(
                    self._strip_markdown_fences(retry_response)
                )

        if parsed is None:
            logger.error(
                "[{agent}] JSON parse failed after retry\nRaw: {raw}",
                agent=self.name,
                raw=raw_response[:300],
            )
            raise JSONParseError(raw_response=raw_response)

        # --- Step 5: Validate against schema ---
        try:
            result = TriageOutput.model_validate(parsed)
        except ValidationError as exc:
            logger.error(
                "[{agent}] Validation failed: {err}",
                agent=self.name,
                err=str(exc),
            )
            raise TriageValidationError(detail=str(exc)) from exc

        elapsed = time.monotonic() - start
        logger.info(
            "[{agent}] Triage complete — severity={sev}, "
            "entities={ent}, landmarks={lm}, keywords={kw}, "
            "elapsed={elapsed:.3f}s",
            agent=self.name,
            sev=result.severity,
            ent=len(result.entities),
            lm=len(result.landmarks),
            kw=len(result.keywords),
            elapsed=elapsed,
        )

        return result

    # -----------------------------------------------------------------------
    # Private helpers
    # -----------------------------------------------------------------------
    @staticmethod
    def _try_parse_json(text: str) -> dict | None:
        """Attempt to parse JSON, returning None on failure instead of raising."""
        try:
            result = json.loads(text)
            if isinstance(result, dict):
                return result
            return None
        except (json.JSONDecodeError, TypeError):
            return None

    @staticmethod
    def _strip_markdown_fences(text: str) -> str:
        """
        Strip markdown code fences from LLM output.

        Handles cases like:
            ```json\n{...}\n```
            ```\n{...}\n```
            Sure! Here is the JSON:\n```json\n{...}\n```
        """
        import re
        # Try to extract content between ```json ... ``` or ``` ... ```
        match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", text, re.DOTALL)
        if match:
            return match.group(1).strip()
        # If no fences found, try to find the first { ... } block
        brace_start = text.find("{")
        brace_end = text.rfind("}")
        if brace_start != -1 and brace_end > brace_start:
            return text[brace_start : brace_end + 1]
        return text

    # -----------------------------------------------------------------------
    # Health check
    # -----------------------------------------------------------------------
    async def health_check(self) -> bool:
        """Verify the Groq provider is reachable."""
        try:
            return await self._provider.health_check()
        except Exception as exc:
            logger.warning(
                "[{agent}] Health check failed: {err}",
                agent=self.name,
                err=str(exc),
            )
            return False
