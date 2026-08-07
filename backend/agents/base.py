from abc import ABC, abstractmethod
from typing import Any


class BaseAgent(ABC):
    """Abstract Base Class for all Sathark AI Agents."""

    @abstractmethod
    async def process(self, input_data: Any) -> Any:
        """Process agent input and return output schema."""
        pass
