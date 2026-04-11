"""Centralized application configuration.

Loads environment variables from a ``.env`` file via python-dotenv and
exposes them as module-level constants consumed by the rest of the app.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

GROQ_API_KEY: str = os.environ.get("GROQ_API_KEY", "")
DEFAULT_MODEL: str = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
MAX_TOKENS: int = int(os.environ.get("MAX_TOKENS", "4096"))
TEMPERATURE: float = float(os.environ.get("TEMPERATURE", "0.2"))
MAX_FILE_SIZE_KB: int = int(os.environ.get("MAX_FILE_SIZE_KB", "100"))


def validate() -> None:
    """Exit early with a helpful message when required config is missing."""
    if not GROQ_API_KEY:
        print(
            "Error: GROQ_API_KEY is not set.\n"
            "Create a .env file (see .env.example) or export the variable:\n"
            "  export GROQ_API_KEY=gsk_your_key_here",
            file=sys.stderr,
        )
        sys.exit(1)
