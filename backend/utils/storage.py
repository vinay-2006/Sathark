# =============================================================================
# utils.storage — File upload persistence layer
# =============================================================================
# Abstracts file storage so that migrating from local disk to Supabase Storage
# (or any S3-compatible service) requires changes only in this file.
#
# Current backend: local filesystem under ``backend/uploads/``.
#
# Usage:
#     from utils.storage import save_image, save_audio, delete_file
#
#     path = await save_image(upload_file)
#     await save_audio(upload_file)
#     delete_file(path)
# =============================================================================

from __future__ import annotations

import os
import uuid
from pathlib import Path

import aiofiles
from fastapi import UploadFile

from utils.exceptions import FileSizeLimitError, InvalidFileTypeError

# ---------------------------------------------------------------------------
# Configuration constants
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent  # …/backend
UPLOADS_DIR = BASE_DIR / "uploads"
IMAGES_DIR = UPLOADS_DIR / "images"
AUDIO_DIR = UPLOADS_DIR / "audio"

# Maximum file sizes
MAX_IMAGE_SIZE_MB: int = 10
MAX_AUDIO_SIZE_MB: int = 25

ALLOWED_IMAGE_EXTENSIONS: set[str] = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_AUDIO_EXTENSIONS: set[str] = {".mp3", ".wav", ".ogg", ".m4a", ".webm"}

ALLOWED_IMAGE_MIME: set[str] = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_AUDIO_MIME: set[str] = {
    "audio/mpeg",
    "audio/wav",
    "audio/ogg",
    "audio/mp4",
    "audio/webm",
    "video/webm",
}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _ensure_dirs() -> None:
    """Create upload directories if they do not exist."""
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)


def _sanitize_extension(filename: str) -> str:
    """Return the lower-cased file extension (e.g. '.jpg')."""
    return Path(filename).suffix.lower()


def _unique_filename(original: str) -> str:
    """Generate a collision-safe filename preserving the original extension."""
    ext = _sanitize_extension(original)
    return f"{uuid.uuid4().hex}{ext}"


async def _read_and_validate_size(file: UploadFile, max_mb: int) -> bytes:
    """
    Read the entire file into memory and validate its size.

    Raises:
        FileSizeLimitError: If the content exceeds *max_mb* megabytes.
    """
    content = await file.read()
    max_bytes = max_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise FileSizeLimitError(max_mb=max_mb)
    return content


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def save_image(file: UploadFile) -> str:
    """
    Validate and persist an image file to the local images directory.

    Args:
        file: The FastAPI ``UploadFile`` object from a multipart request.

    Raises:
        InvalidFileTypeError: If the extension or MIME type is not allowed.
        FileSizeLimitError: If the file exceeds the allowed size.

    Returns:
        Relative path string suitable for storing in the database
        (e.g. ``"uploads/images/abc123.jpg"``).
    """
    _ensure_dirs()

    filename = file.filename or "upload"
    ext = _sanitize_extension(filename)

    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise InvalidFileTypeError(
            filename=filename,
            allowed=sorted(ALLOWED_IMAGE_EXTENSIONS),
        )
    if file.content_type and file.content_type not in ALLOWED_IMAGE_MIME:
        raise InvalidFileTypeError(
            filename=filename,
            allowed=sorted(ALLOWED_IMAGE_MIME),
        )

    content = await _read_and_validate_size(file, MAX_IMAGE_SIZE_MB)

    safe_name = _unique_filename(filename)
    dest = IMAGES_DIR / safe_name

    async with aiofiles.open(dest, "wb") as out:
        await out.write(content)

    return f"uploads/images/{safe_name}"


async def save_audio(file: UploadFile) -> str:
    """
    Validate and persist an audio file to the local audio directory.

    Args:
        file: The FastAPI ``UploadFile`` object from a multipart request.

    Raises:
        InvalidFileTypeError: If the extension or MIME type is not allowed.
        FileSizeLimitError: If the file exceeds the allowed size.

    Returns:
        Relative path string suitable for storing in the database
        (e.g. ``"uploads/audio/abc123.mp3"``).
    """
    _ensure_dirs()

    filename = file.filename or "upload"
    ext = _sanitize_extension(filename)

    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise InvalidFileTypeError(
            filename=filename,
            allowed=sorted(ALLOWED_AUDIO_EXTENSIONS),
        )
    if file.content_type and file.content_type not in ALLOWED_AUDIO_MIME:
        raise InvalidFileTypeError(
            filename=filename,
            allowed=sorted(ALLOWED_AUDIO_MIME),
        )

    content = await _read_and_validate_size(file, MAX_AUDIO_SIZE_MB)

    safe_name = _unique_filename(filename)
    dest = AUDIO_DIR / safe_name

    async with aiofiles.open(dest, "wb") as out:
        await out.write(content)

    return f"uploads/audio/{safe_name}"


def delete_file(relative_path: str) -> None:
    """
    Delete a previously saved file given its relative path.

    Silently no-ops if the file does not exist (idempotent).

    Args:
        relative_path: The path string returned by ``save_image`` or
                       ``save_audio`` (e.g. ``"uploads/images/abc123.jpg"``).
    """
    absolute = BASE_DIR / relative_path
    try:
        os.remove(absolute)
    except FileNotFoundError:
        pass
