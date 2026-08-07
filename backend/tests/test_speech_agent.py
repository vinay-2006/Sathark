# =============================================================================
# tests.test_speech_agent — Unit tests for the Speech Intake Agent
# =============================================================================
# Tests cover:
#   - Voice input → full pipeline (ASR → LangDetect → Translate)
#   - Text input  → simplified pipeline (LangDetect → Translate)
#   - English input bypass (no translation)
#   - Error handling (empty audio, corrupted audio, unsupported language,
#     translation failure, ASR failure)
#   - BaseAgent contract compliance
#   - Health check
#
# All tests use mock providers — zero external dependencies.
# =============================================================================

from __future__ import annotations

import pytest
import pytest_asyncio

from agents.speech.agent import SpeechAgent
from agents.speech.exceptions import (
    CorruptedAudioError,
    EmptyAudioError,
    SpeechProcessingError,
    TranslationError,
    UnsupportedLanguageError,
)
from agents.speech.providers import (
    ASRProvider,
    ASRResult,
    LanguageDetectionResult,
    LanguageDetector,
    TranslationResult,
    Translator,
)
from agents.speech.schemas import InputType


# ---------------------------------------------------------------------------
# Mock providers for testing
# ---------------------------------------------------------------------------
class MockASRProvider(ASRProvider):
    """Controllable ASR mock — returns whatever you configure."""

    def __init__(
        self,
        transcript: str = "test transcript",
        confidence: float = 0.95,
        should_fail: bool = False,
        fail_exception: Exception | None = None,
    ):
        self._transcript = transcript
        self._confidence = confidence
        self._should_fail = should_fail
        self._fail_exception = fail_exception

    async def transcribe(self, audio_data: bytes, mime_type: str) -> ASRResult:
        if self._should_fail:
            raise self._fail_exception or RuntimeError("ASR mock failure")
        return ASRResult(
            transcript=self._transcript,
            confidence=self._confidence,
            duration_seconds=5.0,
        )


class MockLanguageDetector(LanguageDetector):
    """Controllable language detector mock."""

    def __init__(
        self,
        language_code: str = "hi",
        language_name: str = "Hindi",
        confidence: float = 0.95,
        should_fail: bool = False,
    ):
        self._language_code = language_code
        self._language_name = language_name
        self._confidence = confidence
        self._should_fail = should_fail

    async def detect(self, text: str) -> LanguageDetectionResult:
        if self._should_fail:
            raise RuntimeError("Language detection mock failure")
        return LanguageDetectionResult(
            language_code=self._language_code,
            language_name=self._language_name,
            confidence=self._confidence,
        )


class MockTranslator(Translator):
    """Controllable translator mock."""

    def __init__(
        self,
        translated_text: str = "translated text",
        confidence: float = 0.93,
        should_fail: bool = False,
    ):
        self._translated_text = translated_text
        self._confidence = confidence
        self._should_fail = should_fail

    async def translate(
        self,
        text: str,
        source_language: str,
        target_language: str = "en",
    ) -> TranslationResult:
        if self._should_fail:
            raise RuntimeError("Translation mock failure")
        return TranslationResult(
            translated_text=self._translated_text,
            source_language=source_language,
            target_language=target_language,
            confidence=self._confidence,
        )


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
VALID_AUDIO = b"\x00" * 1024  # 1KB of zeros — passes size validation


def _make_agent(
    asr: ASRProvider | None = None,
    lang: LanguageDetector | None = None,
    trans: Translator | None = None,
) -> SpeechAgent:
    """Factory for creating a SpeechAgent with configurable mocks."""
    return SpeechAgent(
        asr_provider=asr or MockASRProvider(),
        language_detector=lang or MockLanguageDetector(),
        translator=trans or MockTranslator(),
    )


# ===================================================================
# VOICE INPUT — Happy Path
# ===================================================================
class TestVoiceInput:
    """Test the full voice pipeline: ASR → LangDetect → Translate."""

    @pytest.mark.asyncio
    async def test_voice_returns_correct_structure(self):
        """process_audio should return a SpeechOutput with all required fields."""
        agent = _make_agent()
        result = await agent.process_audio(audio_data=VALID_AUDIO)

        assert result.transcript == "test transcript"
        assert result.detected_language == "hi"
        assert result.english_translation == "translated text"
        assert result.input_type == InputType.VOICE
        assert 0.0 <= result.confidence <= 1.0

    @pytest.mark.asyncio
    async def test_voice_confidence_is_product_of_all_stages(self):
        """Combined confidence = ASR × LangDetect × Translation."""
        agent = _make_agent(
            asr=MockASRProvider(confidence=0.90),
            lang=MockLanguageDetector(confidence=0.80),
            trans=MockTranslator(confidence=0.70),
        )
        result = await agent.process_audio(audio_data=VALID_AUDIO)

        expected = round(0.90 * 0.80 * 0.70, 4)
        assert result.confidence == expected

    @pytest.mark.asyncio
    async def test_voice_english_skips_translation(self):
        """When source language is English, translation is skipped."""
        agent = _make_agent(
            asr=MockASRProvider(transcript="english text"),
            lang=MockLanguageDetector(language_code="en", language_name="English"),
            trans=MockTranslator(should_fail=True),  # Should NOT be called
        )
        result = await agent.process_audio(audio_data=VALID_AUDIO)

        assert result.detected_language == "en"
        assert result.english_translation == "english text"
        assert result.input_type == InputType.VOICE

    @pytest.mark.asyncio
    async def test_voice_payload_via_process(self):
        """The BaseAgent .process() method should work with a dict payload."""
        agent = _make_agent()
        result = await agent.process({
            "complaint_id": "test-123",
            "input_type": "VOICE",
            "audio_data": VALID_AUDIO,
            "mime_type": "audio/wav",
        })

        assert isinstance(result, dict)
        assert result["transcript"] == "test transcript"
        assert result["input_type"] == "VOICE"


# ===================================================================
# TEXT INPUT — Happy Path
# ===================================================================
class TestTextInput:
    """Test the text-only pipeline: LangDetect → Translate."""

    @pytest.mark.asyncio
    async def test_text_returns_correct_structure(self):
        agent = _make_agent()
        result = await agent.process_text(text="कुछ हिंदी पाठ")

        assert result.transcript == "कुछ हिंदी पाठ"
        assert result.detected_language == "hi"
        assert result.english_translation == "translated text"
        assert result.input_type == InputType.TEXT

    @pytest.mark.asyncio
    async def test_text_english_skips_translation(self):
        agent = _make_agent(
            lang=MockLanguageDetector(language_code="en", language_name="English"),
            trans=MockTranslator(should_fail=True),  # Should NOT be called
        )
        result = await agent.process_text(text="some english complaint")

        assert result.english_translation == "some english complaint"
        assert result.detected_language == "en"

    @pytest.mark.asyncio
    async def test_text_payload_via_process(self):
        agent = _make_agent()
        result = await agent.process({
            "complaint_id": "text-456",
            "input_type": "TEXT",
            "text": "test text input",
        })

        assert isinstance(result, dict)
        assert result["input_type"] == "TEXT"


# ===================================================================
# ERROR HANDLING
# ===================================================================
class TestErrorHandling:
    """Verify all error paths raise the correct domain exceptions."""

    @pytest.mark.asyncio
    async def test_empty_audio_raises_error(self):
        agent = _make_agent()
        with pytest.raises(EmptyAudioError):
            await agent.process_audio(audio_data=None)

    @pytest.mark.asyncio
    async def test_zero_length_audio_raises_error(self):
        agent = _make_agent()
        with pytest.raises(EmptyAudioError):
            await agent.process_audio(audio_data=b"")

    @pytest.mark.asyncio
    async def test_tiny_audio_raises_corrupted(self):
        agent = _make_agent()
        with pytest.raises(CorruptedAudioError):
            await agent.process_audio(audio_data=b"\x00" * 10)

    @pytest.mark.asyncio
    async def test_asr_failure_raises_processing_error(self):
        agent = _make_agent(
            asr=MockASRProvider(should_fail=True),
        )
        with pytest.raises(SpeechProcessingError):
            await agent.process_audio(audio_data=VALID_AUDIO)

    @pytest.mark.asyncio
    async def test_empty_transcript_raises_error(self):
        agent = _make_agent(
            asr=MockASRProvider(transcript="   "),
        )
        with pytest.raises(EmptyAudioError):
            await agent.process_audio(audio_data=VALID_AUDIO)

    @pytest.mark.asyncio
    async def test_language_detection_failure_raises_error(self):
        agent = _make_agent(
            lang=MockLanguageDetector(should_fail=True),
        )
        with pytest.raises(SpeechProcessingError):
            await agent.process_audio(audio_data=VALID_AUDIO)

    @pytest.mark.asyncio
    async def test_translation_failure_raises_error(self):
        agent = _make_agent(
            trans=MockTranslator(should_fail=True),
        )
        with pytest.raises(TranslationError):
            await agent.process_audio(audio_data=VALID_AUDIO)

    @pytest.mark.asyncio
    async def test_empty_text_raises_error(self):
        agent = _make_agent()
        with pytest.raises(SpeechProcessingError):
            await agent.process_text(text="")

    @pytest.mark.asyncio
    async def test_whitespace_text_raises_error(self):
        agent = _make_agent()
        with pytest.raises(SpeechProcessingError):
            await agent.process_text(text="   \n\t  ")


# ===================================================================
# BASE AGENT CONTRACT
# ===================================================================
class TestBaseAgentContract:
    """Verify SpeechAgent fulfils the BaseAgent interface."""

    def test_name_property(self):
        agent = _make_agent()
        assert agent.name == "SpeechAgent"

    @pytest.mark.asyncio
    async def test_health_check_passes_with_healthy_provider(self):
        agent = _make_agent()
        assert await agent.health_check() is True

    @pytest.mark.asyncio
    async def test_process_returns_dict(self):
        agent = _make_agent()
        result = await agent.process({
            "input_type": "VOICE",
            "audio_data": VALID_AUDIO,
        })
        assert isinstance(result, dict)
        assert "transcript" in result
        assert "detected_language" in result
        assert "english_translation" in result
        assert "confidence" in result
        assert "input_type" in result


# ===================================================================
# STUB PROVIDER INTEGRATION
# ===================================================================
class TestStubProviders:
    """Verify the stubs shipped with the agent work end-to-end."""

    @pytest.mark.asyncio
    async def test_stub_providers_full_pipeline(self):
        from agents.speech.stub_providers import (
            StubASRProvider,
            StubLanguageDetector,
            StubTranslator,
        )

        agent = SpeechAgent(
            asr_provider=StubASRProvider(),
            language_detector=StubLanguageDetector(),
            translator=StubTranslator(),
        )
        result = await agent.process_audio(audio_data=VALID_AUDIO)

        assert result.detected_language == "hi"
        assert result.input_type == InputType.VOICE
        assert len(result.english_translation) > 0
        assert result.confidence > 0.0
