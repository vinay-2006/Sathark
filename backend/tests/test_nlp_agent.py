# =============================================================================
# tests.test_nlp_agent — Unit tests for the NLP Processing Agent
# =============================================================================
# Tests cover:
#   - Happy path with analysis + summarisation
#   - Category passthrough (NLP does NOT classify)
#   - Error handling (empty text, analysis failure, summarisation failure)
#   - BaseAgent contract compliance
#   - Stub provider behaviour (keyword severity, entity extraction)
#   - Payload key flexibility (text, transcript, english_translation)
#
# All tests use mock or stub providers — zero external dependencies.
# =============================================================================

from __future__ import annotations

import pytest

from agents.nlp.agent import NLPAgent
from agents.nlp.exceptions import (
    AnalysisFailedError,
    EmptyTextError,
    NLPProcessingError,
    SummarisationFailedError,
)
from agents.nlp.providers import (
    AnalysisResult,
    ComplaintAnalyser,
    Entity,
    Sentiment,
    Severity,
    Summariser,
    SummaryResult,
)
from agents.nlp.schemas import NLPOutput


# ---------------------------------------------------------------------------
# Mock providers
# ---------------------------------------------------------------------------
class MockAnalyser(ComplaintAnalyser):
    """Controllable analyser mock."""

    def __init__(
        self,
        severity: Severity = Severity.HIGH,
        entities: list[Entity] | None = None,
        keywords: list[str] | None = None,
        sentiment: Sentiment = Sentiment.NEGATIVE,
        urgency: float = 0.75,
        confidence: float = 0.90,
        should_fail: bool = False,
    ):
        self._severity = severity
        self._entities = entities or [Entity("landmark", "CBIT Main Gate", 0.95)]
        self._keywords = keywords or ["pothole", "accident"]
        self._sentiment = sentiment
        self._urgency = urgency
        self._confidence = confidence
        self._should_fail = should_fail

    async def analyse(self, text: str, category: str | None = None) -> AnalysisResult:
        if self._should_fail:
            raise RuntimeError("Analyser mock failure")
        return AnalysisResult(
            severity=self._severity,
            entities=self._entities,
            keywords=self._keywords,
            sentiment=self._sentiment,
            urgency_score=self._urgency,
            confidence=self._confidence,
        )


class MockSummariser(Summariser):
    """Controllable summariser mock."""

    def __init__(
        self,
        summary: str = "Test summary of the complaint.",
        confidence: float = 0.85,
        should_fail: bool = False,
    ):
        self._summary = summary
        self._confidence = confidence
        self._should_fail = should_fail

    async def summarise(
        self,
        text: str,
        entities: list[Entity] | None = None,
        category: str | None = None,
    ) -> SummaryResult:
        if self._should_fail:
            raise RuntimeError("Summariser mock failure")
        return SummaryResult(summary=self._summary, confidence=self._confidence)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
SAMPLE_TEXT = "Huge pothole near CBIT Main Gate. Two bikes have already slipped."


def _make_agent(
    analyser: ComplaintAnalyser | None = None,
    summariser: Summariser | None = None,
) -> NLPAgent:
    return NLPAgent(
        analyser=analyser or MockAnalyser(),
        summariser=summariser or MockSummariser(),
    )


# ===================================================================
# HAPPY PATH
# ===================================================================
class TestHappyPath:
    """Test the full NLP pipeline: Analyse → Summarise."""

    @pytest.mark.asyncio
    async def test_returns_correct_structure(self):
        agent = _make_agent()
        result = await agent.process_text(text=SAMPLE_TEXT, category="Road")

        assert isinstance(result, NLPOutput)
        assert result.severity == "High"
        assert result.sentiment == "negative"
        assert len(result.entities) == 1
        assert result.entities[0].value == "CBIT Main Gate"
        assert result.summary == "Test summary of the complaint."
        assert result.category == "Road"
        assert 0.0 <= result.confidence <= 1.0
        assert 0.0 <= result.urgency_score <= 1.0

    @pytest.mark.asyncio
    async def test_confidence_is_product_of_stages(self):
        agent = _make_agent(
            analyser=MockAnalyser(confidence=0.90),
            summariser=MockSummariser(confidence=0.80),
        )
        result = await agent.process_text(text=SAMPLE_TEXT)

        expected = round(0.90 * 0.80, 4)
        assert result.confidence == expected

    @pytest.mark.asyncio
    async def test_category_passthrough(self):
        """NLP does NOT classify — category is passed through unchanged."""
        agent = _make_agent()
        result = await agent.process_text(text=SAMPLE_TEXT, category="Electricity")
        assert result.category == "Electricity"

    @pytest.mark.asyncio
    async def test_no_category_returns_none(self):
        agent = _make_agent()
        result = await agent.process_text(text=SAMPLE_TEXT)
        assert result.category is None

    @pytest.mark.asyncio
    async def test_keywords_extracted(self):
        agent = _make_agent(
            analyser=MockAnalyser(keywords=["pothole", "accident", "gate"]),
        )
        result = await agent.process_text(text=SAMPLE_TEXT)
        assert result.keywords == ["pothole", "accident", "gate"]


# ===================================================================
# PAYLOAD KEY FLEXIBILITY
# ===================================================================
class TestPayloadKeys:
    """Test that .process() accepts text from multiple payload keys."""

    @pytest.mark.asyncio
    async def test_text_key(self):
        agent = _make_agent()
        result = await agent.process({"text": SAMPLE_TEXT})
        assert isinstance(result, dict)
        assert result["severity"] == "High"

    @pytest.mark.asyncio
    async def test_transcript_key(self):
        agent = _make_agent()
        result = await agent.process({"transcript": SAMPLE_TEXT})
        assert isinstance(result, dict)

    @pytest.mark.asyncio
    async def test_english_translation_key(self):
        agent = _make_agent()
        result = await agent.process({"english_translation": SAMPLE_TEXT})
        assert isinstance(result, dict)

    @pytest.mark.asyncio
    async def test_category_in_payload(self):
        agent = _make_agent()
        result = await agent.process({"text": SAMPLE_TEXT, "category": "Water"})
        assert result["category"] == "Water"


# ===================================================================
# ERROR HANDLING
# ===================================================================
class TestErrorHandling:
    """Verify all error paths raise correct domain exceptions."""

    @pytest.mark.asyncio
    async def test_empty_text_raises_error(self):
        agent = _make_agent()
        with pytest.raises(EmptyTextError):
            await agent.process_text(text="")

    @pytest.mark.asyncio
    async def test_whitespace_text_raises_error(self):
        agent = _make_agent()
        with pytest.raises(EmptyTextError):
            await agent.process_text(text="   \n\t  ")

    @pytest.mark.asyncio
    async def test_analysis_failure_raises_error(self):
        agent = _make_agent(analyser=MockAnalyser(should_fail=True))
        with pytest.raises(AnalysisFailedError):
            await agent.process_text(text=SAMPLE_TEXT)

    @pytest.mark.asyncio
    async def test_summarisation_failure_raises_error(self):
        agent = _make_agent(summariser=MockSummariser(should_fail=True))
        with pytest.raises(SummarisationFailedError):
            await agent.process_text(text=SAMPLE_TEXT)

    @pytest.mark.asyncio
    async def test_empty_payload_text_raises_error(self):
        agent = _make_agent()
        with pytest.raises(EmptyTextError):
            await agent.process({"text": ""})


# ===================================================================
# BASE AGENT CONTRACT
# ===================================================================
class TestBaseAgentContract:
    """Verify NLPAgent fulfils the BaseAgent interface."""

    def test_name_property(self):
        agent = _make_agent()
        assert agent.name == "NLPAgent"

    @pytest.mark.asyncio
    async def test_health_check(self):
        agent = _make_agent()
        assert await agent.health_check() is True

    @pytest.mark.asyncio
    async def test_process_returns_dict(self):
        agent = _make_agent()
        result = await agent.process({"text": SAMPLE_TEXT})
        assert isinstance(result, dict)
        required_keys = {
            "severity", "entities", "keywords", "sentiment",
            "urgency_score", "summary", "confidence",
        }
        assert required_keys.issubset(result.keys())


# ===================================================================
# STUB PROVIDER INTEGRATION
# ===================================================================
class TestStubProviders:
    """Verify the stubs shipped with the agent work end-to-end."""

    @pytest.mark.asyncio
    async def test_stub_full_pipeline(self):
        from agents.nlp.stub_providers import StubComplaintAnalyser, StubSummariser

        agent = NLPAgent(
            analyser=StubComplaintAnalyser(),
            summariser=StubSummariser(),
        )
        result = await agent.process_text(
            text="Huge pothole near CBIT Main Gate. Two bikes have already slipped.",
            category="Road",
        )

        assert result.severity == "High"  # "pothole" and "slipped" are HIGH keywords
        assert result.sentiment in {"negative", "neutral"}  # depends on keyword overlap
        assert result.urgency_score >= 0.5
        assert len(result.summary) > 0
        assert result.category == "Road"

    @pytest.mark.asyncio
    async def test_stub_entity_extraction(self):
        """Stub should extract 'CBIT Main Gate' as a landmark entity."""
        from agents.nlp.stub_providers import StubComplaintAnalyser, StubSummariser

        agent = NLPAgent(
            analyser=StubComplaintAnalyser(),
            summariser=StubSummariser(),
        )
        result = await agent.process_text(
            text="Water leak near MG Road Junction causing flooding.",
            category="Water",
        )

        entity_values = [e.value for e in result.entities]
        assert "MG Road Junction" in entity_values

    @pytest.mark.asyncio
    async def test_stub_severity_critical(self):
        """Stub should detect CRITICAL severity for death/collapse keywords."""
        from agents.nlp.stub_providers import StubComplaintAnalyser, StubSummariser

        agent = NLPAgent(
            analyser=StubComplaintAnalyser(),
            summariser=StubSummariser(),
        )
        result = await agent.process_text(
            text="Building collapsed in the area. People feared dead.",
        )

        assert result.severity == "Critical"
        assert result.urgency_score >= 0.90

    @pytest.mark.asyncio
    async def test_stub_severity_low(self):
        """Stub should detect LOW severity for mild complaints."""
        from agents.nlp.stub_providers import StubComplaintAnalyser, StubSummariser

        agent = NLPAgent(
            analyser=StubComplaintAnalyser(),
            summariser=StubSummariser(),
        )
        result = await agent.process_text(
            text="The park bench could use some repainting.",
        )

        assert result.severity == "Low"

    @pytest.mark.asyncio
    async def test_default_stubs_when_none_provided(self):
        """NLPAgent should auto-initialise with stubs when no providers given."""
        agent = NLPAgent()
        result = await agent.process_text(text=SAMPLE_TEXT, category="Road")
        assert isinstance(result, NLPOutput)
        assert result.severity in {"Critical", "High", "Medium", "Low"}
