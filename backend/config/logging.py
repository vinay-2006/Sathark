# =============================================================================
# SATHARK AI Pipeline — Logging Configuration
# =============================================================================
# Structured logging via loguru, configured once at application startup.
# =============================================================================

from __future__ import annotations

import sys

from loguru import logger

from config.settings import Settings


def setup_logging(settings: Settings) -> None:
    """
    Initialise application-wide logging.

    • Removes default loguru sink to avoid duplicate output.
    • Adds a structured JSON or human-readable sink depending on settings.
    • Log level is controlled via ``settings.log_level``.
    """
    logger.remove()  # Remove default stderr handler

    log_format: str
    if settings.log_format == "json":
        # Structured JSON — ideal for production log aggregators
        log_format = (
            '{{"timestamp":"{time:YYYY-MM-DDTHH:mm:ss.SSS}","level":"{level}",'
            '"module":"{module}","function":"{function}","line":{line},'
            '"message":"{message}"}}'
        )
    else:
        # Human-readable — convenient during local development
        log_format = (
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{module}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> — "
            "<level>{message}</level>"
        )

    logger.add(
        sys.stderr,
        format=log_format,
        level=settings.log_level.upper(),
        colorize=settings.log_format != "json",
        enqueue=True,   # thread-safe
        backtrace=settings.is_development,
        diagnose=settings.is_development,
    )

    logger.info("Logging initialised — level={level}", level=settings.log_level)
