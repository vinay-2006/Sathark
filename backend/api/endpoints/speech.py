# =============================================================================
# api.endpoints.speech — POST /speech endpoint
# =============================================================================
# Thin HTTP layer — accepts multipart/form-data audio, delegates all
# processing to SpeechService, and returns a structured JSON response.
#
# PRD §13: "The Speech Intake Agent handles voice-based complaint
#           submissions by converting speech to text, detecting the spoken
#           language, and generating a clean transcript."
#
# This endpoint does NOT:
#   - Perform NLP, duplicate detection, or triage
#   - Persist to database
#   - Create incidents
# =============================================================================

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from loguru import logger

from services.speech_service import (
    SpeechService,
    SpeechValidationError,
    SpeechAPIError,
    get_speech_service,
)

router = APIRouter()


@router.post(
    "/",
    summary="Process voice complaint audio",
    description=(
        "Upload an audio file to transcribe, detect language, and translate "
        "to English using Groq Whisper-large-v3. "
        "Supported formats: WAV, MP3, MP4, M4A, OGG, WebM, FLAC. "
        "Maximum file size: 25 MB."
    ),
    response_description="Structured transcript with language detection and translation.",
    status_code=status.HTTP_200_OK,
    responses={
        200: {
            "description": "Successful transcription",
            "content": {
                "application/json": {
                    "example": {
                        "transcript": "Road par bada gaddha hai CBIT ke paas",
                        "detected_language": "hi",
                        "english_translation": "There is a big pothole on the road near CBIT",
                        "confidence": 0.92,
                    }
                }
            },
        },
        400: {"description": "Invalid audio file (wrong format, empty, too large)"},
        502: {"description": "Groq API failure"},
        503: {"description": "GROQ_API_KEY not configured"},
    },
)
async def process_speech(
    file: UploadFile = File(
        ...,
        description="Audio file (WAV, MP3, MP4, M4A, OGG, WebM, FLAC). Max 25 MB.",
    ),
    service: SpeechService = Depends(get_speech_service),
) -> dict:
    """
    Accept a voice complaint audio file and return a structured transcript.

    Steps:
        1. Read and validate the uploaded audio file.
        2. Send to Groq Whisper-large-v3 for transcription.
        3. Auto-detect language; translate to English if needed.
        4. Return structured JSON response.

    Returns::

        {
            "transcript": "...",
            "detected_language": "...",
            "english_translation": "...",
            "confidence": 0.92
        }
    """
    # --- Read uploaded file ---
    logger.info(
        "[POST /speech] Received upload — filename={f}, content_type={ct}",
        f=file.filename,
        ct=file.content_type,
    )

    try:
        audio_data = await file.read()
    except Exception as exc:
        logger.error("[POST /speech] Failed to read uploaded file: {}", str(exc))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to read uploaded audio file.",
        )

    logger.debug(
        "[POST /speech] File read — bytes={size}",
        size=len(audio_data),
    )

    # --- Process via SpeechService ---
    try:
        result = await service.process_audio(
            audio_data=audio_data,
            filename=file.filename or "audio.wav",
            content_type=file.content_type or "audio/wav",
        )
    except SpeechValidationError as exc:
        logger.warning("[POST /speech] Validation error: {}", exc.detail)
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.detail,
        )
    except SpeechAPIError as exc:
        logger.error("[POST /speech] API error: {}", exc.detail)
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.detail,
        )
    except Exception as exc:
        logger.exception("[POST /speech] Unexpected error")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Speech processing failed: {str(exc)}",
        )

    logger.info(
        "[POST /speech] Success — lang={lang}, confidence={conf:.4f}",
        lang=result.detected_language,
        conf=result.confidence,
    )

    return result.to_dict()
