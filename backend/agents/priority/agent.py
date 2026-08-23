from typing import Optional
from agents.base import BaseAgent
from agents.priority.engine import PriorityEngine
from agents.priority.constants import PriorityEngineConfig
from agents.priority.schemas import PriorityInput, PriorityOutput


class PriorityAgent(BaseAgent):
    """
    Priority Intelligence Agent.
    Evaluates the 7 PRD scored factors using stored evidence only.
    Preserves NLP/CV confidence as informational metadata without penalizing priority.
    """
    def __init__(self, config: Optional[PriorityEngineConfig] = None):
        self.engine = PriorityEngine(config=config)

    @property
    def name(self) -> str:
        return "PriorityAgent"

    async def process(self, input_data: PriorityInput) -> PriorityOutput:
        return self.engine.calculate(input_data)
