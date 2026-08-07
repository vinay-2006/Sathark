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

        # --- Step 4: Parse JSON ---
        try:
            parsed = json.loads(raw_response)
        except (json.JSONDecodeError, TypeError) as exc:
            logger.error(
                "[{agent}] JSON parse failed: {err}\nRaw: {raw}",
                agent=self.name,
                err=str(exc),
                raw=raw_response[:300],
            )
            raise JSONParseError(raw_response=raw_response) from exc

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
