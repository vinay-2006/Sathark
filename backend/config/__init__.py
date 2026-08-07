# =============================================================================
# config — Application configuration package
# =============================================================================
# Re-exports for convenient imports:
#   from config import get_settings, setup_logging
# =============================================================================

from config.logging import setup_logging
from config.settings import Settings, get_settings

__all__ = [
    "Settings",
    "get_settings",
    "setup_logging",
]
