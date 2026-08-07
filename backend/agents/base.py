# =============================================================================
# agents.base — Abstract base class for all pipeline agents
# =============================================================================
# Every agent MUST inherit from ``BaseAgent`` and implement ``process()``.
# This guarantees a uniform interface for the PipelineService orchestrator.
# =============================================================================

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict


class BaseAgent(ABC):
    """
    Contract that every pipeline agent must fulfil.

    Subclasses:
        - SpeechAgent
        - NLPAgent
        - DuplicateAgent
        - TriageAgent
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable agent name (used in logs and error messages)."""
        ...

    @abstractmethod
    async def process(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run the agent's core logic on the given payload.

        Args:
            payload: Dictionary containing at minimum ``complaint_id``
                     and any data produced by upstream agents.

        Returns:
            Dictionary of results to be merged into the complaint record.

        Raises:
            AgentProcessingError: If the agent fails irrecoverably.
        """
        ...

    async def health_check(self) -> bool:
        """
        Optional liveness probe for the agent's backing service.

        Returns ``True`` by default.  Override to add real checks
        (e.g. ping an external model API).
        """
        return True
