"""Abstract provider interface for the Summarization Agent."""

from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """Abstract base class for LLM inference providers."""

    @abstractmethod
    async def generate_summary(self, system_prompt: str, user_prompt: str) -> str:
        """Generates an incident summary given system and user prompts.

        Args:
            system_prompt: System instructions for the model.
            user_prompt: Structured incident data user prompt.

        Returns:
            The generated summary string.

        Raises:
            ProviderError: If API call fails or returns an invalid payload.
        """
        pass
