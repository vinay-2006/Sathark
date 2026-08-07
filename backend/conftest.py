# =============================================================================
# conftest.py — Pytest root configuration
# =============================================================================
# Ensures the backend directory is on sys.path so tests can import
# application modules (agents, config, schemas, etc.) without install.
# =============================================================================

import sys
from pathlib import Path

# Add the backend directory to Python path
sys.path.insert(0, str(Path(__file__).resolve().parent))
