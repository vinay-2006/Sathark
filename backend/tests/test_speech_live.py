# =============================================================================
# tests.test_speech_live — Live Groq Whisper integration tests
# =============================================================================
# Sends REAL audio files to the Groq Whisper API. Requires:
#   - GROQ_API_KEY set in .env
#   - Audio files in tests/speech_test/Sample Recordings/
#
# Run:
#   pytest tests/test_speech_live.py -v -s
# =============================================================================

from __future__ import annotations

import json
import sys
import os
import pytest
from pathlib import Path

from services.speech_service import SpeechService


def _safe_print(text: str) -> None:
    """Print Unicode text safely on Windows (cp1252 fallback)."""
    try:
        sys.stdout.buffer.write((text + "\n").encode("utf-8"))
        sys.stdout.buffer.flush()
    except Exception:
        print(text.encode("ascii", errors="replace").decode("ascii"))

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
AUDIO_DIR = Path(__file__).parent / "speech_test" / "Sample Recordings"


def _get_audio_files() -> list[Path]:
    """Collect all audio files from the test directory."""
    if not AUDIO_DIR.exists():
        return []
    return sorted(AUDIO_DIR.glob("*.mp3"))


AUDIO_FILES = _get_audio_files()


# ---------------------------------------------------------------------------
# Skip if no API key or no audio files
# ---------------------------------------------------------------------------
def _has_groq_key() -> bool:
    from config.settings import get_settings
    s = get_settings()
    return bool(s.groq_api_key)


skip_no_key = pytest.mark.skipif(
    not _has_groq_key(),
    reason="GROQ_API_KEY not set in .env",
)
skip_no_files = pytest.mark.skipif(
    len(AUDIO_FILES) == 0,
    reason="No audio files in tests/speech_test/Sample Recordings/",
)


# ---------------------------------------------------------------------------
# Service fixture
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def speech_service() -> SpeechService:
    return SpeechService()


# ===========================================================================
# LIVE TESTS — Individual files
# ===========================================================================
@skip_no_key
@skip_no_files
class TestLiveWhisperTranscription:
    """Send each Telugu audio file to Groq Whisper and verify the response."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("audio_file", AUDIO_FILES, ids=[f.stem for f in AUDIO_FILES])
    async def test_transcribe_audio_file(self, audio_file: Path, speech_service):
        """
        For each audio file:
          1. Read the file bytes
          2. Send to SpeechService.process_audio()
          3. Verify structured response
        """
        audio_data = audio_file.read_bytes()

        result = await speech_service.process_audio(
            audio_data=audio_data,
            filename=audio_file.name,
            content_type="audio/mpeg",
        )

        # --- Assertions ---
        # 1. Transcript is non-empty
        assert result.transcript, f"Empty transcript for {audio_file.name}"
        assert len(result.transcript.strip()) > 0

        # 2. Language detected
        assert result.detected_language, f"No language for {audio_file.name}"
        assert len(result.detected_language) >= 2  # ISO 639-1

        # 3. English translation exists
        assert result.english_translation, f"No translation for {audio_file.name}"
        assert len(result.english_translation.strip()) > 0

        # 4. Confidence is valid
        assert 0.0 < result.confidence <= 1.0, (
            f"Invalid confidence {result.confidence} for {audio_file.name}"
        )

        # 5. Response keys match PRD spec
        d = result.to_dict()
        assert set(d.keys()) == {
            "transcript", "detected_language",
            "english_translation", "confidence",
        }

        # --- Print results for manual review ---
        _safe_print(f"\n{'='*60}")
        _safe_print(f"File:        {audio_file.name}")
        _safe_print(f"Transcript:  {result.transcript}")
        _safe_print(f"Language:    {result.detected_language}")
        _safe_print(f"Translation: {result.english_translation}")
        _safe_print(f"Confidence:  {result.confidence:.4f}")
        _safe_print(f"{'='*60}")


# ===========================================================================
# LIVE TEST — Full batch summary
# ===========================================================================
@skip_no_key
@skip_no_files
class TestLiveWhisperBatch:
    """Process all audio files and produce a summary report."""

    @pytest.mark.asyncio
    async def test_batch_all_files(self, speech_service):
        """Process every audio file and save results to JSON + print summary."""
        results = []

        for audio_file in AUDIO_FILES:
            audio_data = audio_file.read_bytes()

            try:
                result = await speech_service.process_audio(
                    audio_data=audio_data,
                    filename=audio_file.name,
                    content_type="audio/mpeg",
                )
                results.append({
                    "file": audio_file.stem,
                    "transcript": result.transcript,
                    "language": result.detected_language,
                    "translation": result.english_translation,
                    "confidence": result.confidence,
                    "status": "OK",
                })
            except Exception as exc:
                results.append({
                    "file": audio_file.stem,
                    "transcript": "",
                    "language": "",
                    "translation": "",
                    "confidence": 0.0,
                    "status": f"FAIL: {exc}",
                })

        # --- Save results to JSON file ---
        output_path = Path(__file__).parent / "speech_test" / "results.json"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        # --- Print summary ---
        _safe_print(f"\n\n{'='*100}")
        _safe_print(f"GROQ WHISPER LIVE TEST RESULTS - {len(results)} files")
        _safe_print(f"{'='*100}")

        passed = 0
        for r in results:
            _safe_print(
                f"  [{r['status']}] {r['file']}  |  lang={r['language']}  "
                f"|  conf={r['confidence']:.4f}  |  translation={r['translation'][:60]}"
            )
            if r["status"] == "OK":
                passed += 1

        _safe_print(f"\n{'='*100}")
        _safe_print(f"RESULT: {passed}/{len(results)} passed")
        _safe_print(f"Results saved to: {output_path}")
        _safe_print(f"{'='*100}\n")

        # At least 80% should pass
        assert passed >= len(results) * 0.8, (
            f"Only {passed}/{len(results)} files processed successfully"
        )
