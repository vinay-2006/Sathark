# =============================================================================
# services.pipeline_service — AI agent pipeline orchestrator
# =============================================================================
# Coordinates the four-agent pipeline:
#   1. Speech Intake Agent   → transcription / normalisation
#   2. NLP Agent             → entity extraction & classification
#   3. Duplicate Detection   → similarity check against existing complaints
#   4. Triage Agent          → priority assignment & routing
#
# Each agent is injected as a dependency so they can be swapped, mocked,
# or individually disabled.
#
# TODO:
#   - Accept agent instances via constructor injection.
#   - Implement ``run_pipeline`` to orchestrate sequential agent execution.
#   - Add error handling, retry logic, and per-agent timeout.
#   - Emit observability events (traces / metrics) at each stage.
# =============================================================================

from __future__ import annotations

from uuid import UUID

from loguru import logger

from agents.speech.agent import SpeechAgent
from agents.speech.stub_providers import (
    StubASRProvider,
    StubLanguageDetector,
    StubTranslator,
)
from agents.nlp.agent import NLPAgent
from agents.duplicate.agent import DuplicateAgent
from agents.triage.agent import TriageAgent
from schemas.complaint import ComplaintResponse


class PipelineService:
    """
    Orchestrates the full AI processing pipeline for a complaint.

    Usage (via DI):
        pipeline: PipelineService = Depends(get_pipeline_service)
        result = await pipeline.run(complaint_id)
    """

    def __init__(
        self,
        speech_agent: SpeechAgent,
        nlp_agent: NLPAgent,
        duplicate_agent: DuplicateAgent,
        triage_agent: TriageAgent,
    ) -> None:
        self._speech = speech_agent
        self._nlp = nlp_agent
        self._duplicate = duplicate_agent
        self._triage = triage_agent

    async def run(self, complaint_id: UUID) -> ComplaintResponse:
        """
        Execute the full four-agent pipeline on a complaint.

        Pipeline stages:
            1. Speech  → transcribe / normalise raw input
            2. NLP     → extract entities, classify category & sentiment
            3. Duplicate → compute similarity, flag duplicates
            4. Triage  → assign priority and route to department

        TODO: Implement each stage, updating the complaint record after
              every successful step.
        """
        logger.info("Starting pipeline for complaint={}", complaint_id)
        raise NotImplementedError("PipelineService.run is not yet implemented.")


# ---------------------------------------------------------------------------
# Dependency provider
# ---------------------------------------------------------------------------
def get_pipeline_service() -> PipelineService:
    """
    FastAPI dependency that assembles the pipeline with all four agents.

    SpeechAgent is fully wired with stub providers.
    TODO: Swap stubs for real providers once AI APIs are integrated.
    TODO: Resolve NLP/Duplicate/Triage agents via their own DI providers.
    """
    speech_agent = SpeechAgent(
        asr_provider=StubASRProvider(),
        language_detector=StubLanguageDetector(),
        translator=StubTranslator(),
    )

    return PipelineService(
        speech_agent=speech_agent,
        nlp_agent=NLPAgent(),
        duplicate_agent=DuplicateAgent(),
        triage_agent=TriageAgent(),
    )
