# =============================================================================
# tests.test_speech_api — Unit tests for POST /speech and SpeechService
# =============================================================================
# Tests cover:
#   - Valid audio upload → successful transcript
#   - Empty/missing file → 400
#   - Unsupported format → 400
#   - File too large → 400
#   - File too small → 400
#   - Groq API timeout → 502
#   - Groq API failure → 502
#   - Groq auth failure → 502
#   - Missing GROQ_API_KEY → 503
#   - SpeechService validation logic (unit)
#   - Non-English → translation call
#
# All tests mock the Groq SDK — zero real API calls.
# =============================================================================

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock
from fastapi.testclient import TestClient
from io import BytesIO

from services.speech_service import (
    SpeechService,
    SpeechValidationError,
    SpeechAPIError,
    SpeechResponse,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
FAKE_WAV = b"\x00" * 500  # Minimal valid-sized fake audio
FAKE_LARGE = b"\x00" * (26 * 1024 * 1024)  # >25 MB
FAKE_TINY = b"\x00" * 10  # Too small


def _make_mock_transcription(
    text: str = "Road par bada gaddha hai CBIT ke paas",
    language: str = "hi",
    duration: float = 3.5,
):
    """Create a mock Groq transcription response."""
    mock = MagicMock()
    mock.text = text
    mock.language = language
    mock.duration = duration
    return mock


def _make_mock_translation(
    text: str = "There is a big pothole on the road near CBIT",
):
    """Create a mock Groq translation response."""
    mock = MagicMock()
    mock.text = text
    return mock


# ===========================================================================
# SPEECH SERVICE — VALIDATION TESTS
# ===========================================================================
class TestSpeechServiceValidation:
    """Test SpeechService.validate_audio() directly."""

    def _make_service(self) -> SpeechService:
        return SpeechService(groq_api_key="test-key")

    def test_valid_wav(self):
        svc = self._make_service()
        svc.validate_audio(FAKE_WAV, "recording.wav", "audio/wav")
        # Should not raise

    def test_valid_mp3(self):
        svc = self._make_service()
        svc.validate_audio(FAKE_WAV, "recording.mp3", "audio/mpeg")

    def test_empty_file_raises(self):
        svc = self._make_service()
        with pytest.raises(SpeechValidationError, match="empty"):
            svc.validate_audio(b"", "audio.wav", "audio/wav")

    def test_none_file_raises(self):
        svc = self._make_service()
        with pytest.raises(SpeechValidationError, match="empty"):
            svc.validate_audio(None, "audio.wav", "audio/wav")

    def test_too_small_raises(self):
        svc = self._make_service()
        with pytest.raises(SpeechValidationError, match="too small"):
            svc.validate_audio(FAKE_TINY, "audio.wav", "audio/wav")

    def test_too_large_raises(self):
        svc = self._make_service()
        with pytest.raises(SpeechValidationError, match="too large"):
            svc.validate_audio(FAKE_LARGE, "audio.wav", "audio/wav")

    def test_unsupported_mime_and_ext_raises(self):
        svc = self._make_service()
        with pytest.raises(SpeechValidationError, match="Unsupported"):
            svc.validate_audio(FAKE_WAV, "audio.xyz", "video/mp4")

    def test_unsupported_mime_valid_ext_passes(self):
        """Fall back to extension check if MIME type not recognized."""
        svc = self._make_service()
        svc.validate_audio(FAKE_WAV, "recording.flac", "application/octet-stream")


# ===========================================================================
# SPEECH SERVICE — PROCESSING TESTS (mocked Groq)
# ===========================================================================
class TestSpeechServiceProcessing:
    """Test SpeechService.process_audio() with mocked Groq provider."""

    @pytest.mark.asyncio
    async def test_english_audio_single_call(self):
        """English audio → transcribe only, no translation call."""
        svc = SpeechService(groq_api_key="test-key")

        mock_transcription = _make_mock_transcription(
            text="Large pothole near CBIT Main Gate",
            language="en",
            duration=2.5,
        )

        with patch.object(
            svc, "_get_provider"
        ) as mock_get:
            mock_provider = AsyncMock()
            mock_provider.transcribe.return_value = MagicMock(
                transcript="Large pothole near CBIT Main Gate",
                confidence=0.92,
                duration_seconds=2.5,
                metadata={"model": "whisper-large-v3", "detected_language": "en", "api_latency_seconds": 0.5},
            )
            mock_get.return_value = mock_provider

            result = await svc.process_audio(FAKE_WAV, "test.wav", "audio/wav")

            assert result.transcript == "Large pothole near CBIT Main Gate"
            assert result.detected_language == "en"
            assert result.english_translation == "Large pothole near CBIT Main Gate"
            assert result.confidence == 0.92

            mock_provider.transcribe.assert_called_once()
            mock_provider.translate_audio.assert_not_called()

    @pytest.mark.asyncio
    async def test_hindi_audio_calls_translation(self):
        """Non-English audio → transcribe + translate."""
        svc = SpeechService(groq_api_key="test-key")

        with patch.object(svc, "_get_provider") as mock_get:
            mock_provider = AsyncMock()
            mock_provider.transcribe.return_value = MagicMock(
                transcript="Road par bada gaddha hai",
                confidence=0.92,
                duration_seconds=3.0,
                metadata={"model": "whisper-large-v3", "detected_language": "hi", "api_latency_seconds": 0.4},
            )
            mock_provider.translate_audio.return_value = MagicMock(
                translated_text="There is a big pothole on the road",
                source_language="auto",
                target_language="en",
                confidence=0.90,
            )
            mock_get.return_value = mock_provider

            result = await svc.process_audio(FAKE_WAV, "test.wav", "audio/wav")

            assert result.transcript == "Road par bada gaddha hai"
            assert result.detected_language == "hi"
            assert result.english_translation == "There is a big pothole on the road"
            assert result.confidence == round(0.92 * 0.90, 4)

            mock_provider.transcribe.assert_called_once()
            mock_provider.translate_audio.assert_called_once()

    @pytest.mark.asyncio
    async def test_translation_failure_falls_back_gracefully(self):
        """If translation fails, use original transcript as fallback."""
        svc = SpeechService(groq_api_key="test-key")

        with patch.object(svc, "_get_provider") as mock_get:
            mock_provider = AsyncMock()
            mock_provider.transcribe.return_value = MagicMock(
                transcript="Telugu lo complaint",
                confidence=0.88,
                duration_seconds=2.0,
                metadata={"model": "whisper-large-v3", "detected_language": "te", "api_latency_seconds": 0.3},
            )
            mock_provider.translate_audio.side_effect = Exception("Translation API down")
            mock_get.return_value = mock_provider

            result = await svc.process_audio(FAKE_WAV, "test.wav", "audio/wav")

            # Should fall back to transcript
            assert result.english_translation == "Telugu lo complaint"
            assert result.detected_language == "te"

    @pytest.mark.asyncio
    async def test_transcription_failure_raises_api_error(self):
        """Groq transcription failure → SpeechAPIError."""
        svc = SpeechService(groq_api_key="test-key")

        with patch.object(svc, "_get_provider") as mock_get:
            mock_provider = AsyncMock()
            mock_provider.transcribe.side_effect = Exception("Groq API error 500")
            mock_get.return_value = mock_provider

            with pytest.raises(SpeechAPIError, match="Transcription failed"):
                await svc.process_audio(FAKE_WAV, "test.wav", "audio/wav")

    @pytest.mark.asyncio
    async def test_missing_api_key_raises_error(self):
        """No GROQ_API_KEY → SpeechAPIError on process."""
        svc = SpeechService(groq_api_key="")

        with pytest.raises(SpeechAPIError, match="GROQ_API_KEY"):
            await svc.process_audio(FAKE_WAV, "test.wav", "audio/wav")

    @pytest.mark.asyncio
    async def test_validation_failure_raises_before_api(self):
        """Invalid audio should fail BEFORE making any API call."""
        svc = SpeechService(groq_api_key="test-key")

        with pytest.raises(SpeechValidationError, match="empty"):
            await svc.process_audio(b"", "test.wav", "audio/wav")


# ===========================================================================
# SPEECH RESPONSE DTO
# ===========================================================================
class TestSpeechResponse:
    """Test the SpeechResponse data structure."""

    def test_to_dict(self):
        resp = SpeechResponse(
            transcript="Test transcript",
            detected_language="en",
            english_translation="Test transcript",
            confidence=0.9234567,
        )
        d = resp.to_dict()
        assert d == {
            "transcript": "Test transcript",
            "detected_language": "en",
            "english_translation": "Test transcript",
            "confidence": 0.9235,  # rounded to 4 decimals
        }

    def test_to_dict_keys_match_spec(self):
        """Response keys must match the exact PRD specification."""
        resp = SpeechResponse(
            transcript="x",
            detected_language="hi",
            english_translation="y",
            confidence=0.92,
        )
        d = resp.to_dict()
        assert set(d.keys()) == {
            "transcript",
            "detected_language",
            "english_translation",
            "confidence",
        }


# ===========================================================================
# API ENDPOINT TESTS (via TestClient + FastAPI dependency_overrides)
# ===========================================================================
class TestSpeechEndpoint:
    """Test POST /speech via FastAPI TestClient."""

    def _get_app_and_client(self):
        """Import app and return (app, TestClient)."""
        from main import app
        return app, TestClient(app)

    def _make_mock_service(self, return_value=None, side_effect=None):
        """Create a mock SpeechService."""
        mock_svc = AsyncMock(spec=SpeechService)
        if return_value is not None:
            mock_svc.process_audio.return_value = return_value
        if side_effect is not None:
            mock_svc.process_audio.side_effect = side_effect
        return mock_svc

    def test_missing_file_returns_422(self):
        """No file field → 422 Unprocessable Entity."""
        _, client = self._get_app_and_client()
        response = client.post("/api/v1/speech/")
        assert response.status_code == 422

    def test_valid_audio_returns_200(self):
        """Valid audio with mocked service → 200 + correct JSON."""
        from services.speech_service import get_speech_service as real_dep

        app, client = self._get_app_and_client()

        mock_response = SpeechResponse(
            transcript="Big pothole on main road",
            detected_language="en",
            english_translation="Big pothole on main road",
            confidence=0.92,
        )
        mock_svc = self._make_mock_service(return_value=mock_response)

        app.dependency_overrides[real_dep] = lambda: mock_svc
        try:
            response = client.post(
                "/api/v1/speech/",
                files={"file": ("test.wav", BytesIO(FAKE_WAV), "audio/wav")},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["transcript"] == "Big pothole on main road"
            assert data["detected_language"] == "en"
            assert data["english_translation"] == "Big pothole on main road"
            assert data["confidence"] == 0.92
        finally:
            app.dependency_overrides.pop(real_dep, None)

    def test_validation_error_returns_400(self):
        """SpeechValidationError from service → 400."""
        from services.speech_service import get_speech_service as real_dep

        app, client = self._get_app_and_client()
        mock_svc = self._make_mock_service(
            side_effect=SpeechValidationError("Unsupported audio format"),
        )

        app.dependency_overrides[real_dep] = lambda: mock_svc
        try:
            response = client.post(
                "/api/v1/speech/",
                files={"file": ("test.xyz", BytesIO(FAKE_WAV), "audio/xyz")},
            )
            assert response.status_code == 400
            assert "Unsupported" in response.json()["detail"]
        finally:
            app.dependency_overrides.pop(real_dep, None)

    def test_api_error_returns_502(self):
        """SpeechAPIError from service → 502."""
        from services.speech_service import get_speech_service as real_dep

        app, client = self._get_app_and_client()
        mock_svc = self._make_mock_service(
            side_effect=SpeechAPIError("Groq API timed out"),
        )

        app.dependency_overrides[real_dep] = lambda: mock_svc
        try:
            response = client.post(
                "/api/v1/speech/",
                files={"file": ("test.wav", BytesIO(FAKE_WAV), "audio/wav")},
            )
            assert response.status_code == 502
            assert "timed out" in response.json()["detail"]
        finally:
            app.dependency_overrides.pop(real_dep, None)

    def test_missing_api_key_returns_503(self):
        """SpeechAPIError with 503 → propagated to response."""
        from services.speech_service import get_speech_service as real_dep

        app, client = self._get_app_and_client()
        mock_svc = self._make_mock_service(
            side_effect=SpeechAPIError(
                detail="GROQ_API_KEY is not configured.",
                status_code=503,
            ),
        )

        app.dependency_overrides[real_dep] = lambda: mock_svc
        try:
            response = client.post(
                "/api/v1/speech/",
                files={"file": ("test.wav", BytesIO(FAKE_WAV), "audio/wav")},
            )
            assert response.status_code == 503
            assert "GROQ_API_KEY" in response.json()["detail"]
        finally:
            app.dependency_overrides.pop(real_dep, None)

    def test_hindi_audio_returns_translation(self):
        """Non-English audio → response includes both transcript and translation."""
        from services.speech_service import get_speech_service as real_dep

        app, client = self._get_app_and_client()

        mock_response = SpeechResponse(
            transcript="Road par bada gaddha hai",
            detected_language="hi",
            english_translation="There is a big pothole on the road",
            confidence=0.828,
        )
        mock_svc = self._make_mock_service(return_value=mock_response)

        app.dependency_overrides[real_dep] = lambda: mock_svc
        try:
            response = client.post(
                "/api/v1/speech/",
                files={"file": ("voice.mp3", BytesIO(FAKE_WAV), "audio/mpeg")},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["detected_language"] == "hi"
            assert data["transcript"] != data["english_translation"]
            assert "pothole" in data["english_translation"]
        finally:
            app.dependency_overrides.pop(real_dep, None)
