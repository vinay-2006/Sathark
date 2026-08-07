# =============================================================================
# agents.nlp.providers — Abstract LLM provider interface
# =============================================================================
# Defines the contract that any LLM backend must fulfil for triage inference.
# Concrete implementations: GroqProvider (groq_provider.py).
# =============================================================================

from __future__ import annotations

from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """
    Abstract interface for a single-inference LLM provider.

    The triage agent calls ``infer()`` with a system prompt and user message
    and expects raw text back (which should be valid JSON).
    """

    @abstractmethod
    async def infer(self, system_prompt: str, user_message: str) -> str:
        """
        Send a single inference request to the LLM.

        Args:
            system_prompt: The system-level instruction (loaded from disk).
            user_message:  The user-facing message (complaint + category).

        Returns:
            Raw text response from the model (expected to be valid JSON).

        Raises:
            GroqInferenceError: If the API call fails.
        """
        ...

    @property
    def provider_name(self) -> str:
        return self.__class__.__name__

    async def health_check(self) -> bool:
        """Optional liveness probe for the provider."""
        return True
