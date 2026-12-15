"""Central configuration for Student Mentor AI.

Every model name, path, and tunable value lives here so it can be changed in
one place. Other modules import these constants instead of hard-coding values.
"""

import os
from pathlib import Path

# --- Gemini model -----------------------------------------------------------
# D-1 (resolved 2026-12-15): verified live with the project key.
# "gemini-3.5-flash" works but its free-tier daily quota (20 requests) is easy
# to exhaust, and then every call returns 429. "gemini-3.5-flash-lite" has
# separate quota and is the default here. Override with GEMINI_MODEL_ID in
# .env if you want a different model (no code change needed).
MODEL_ID = os.getenv("GEMINI_MODEL_ID", "gemini-3.5-flash-lite")

# If the primary model is temporarily overloaded (503) or out of quota (429),
# the app automatically tries these in order. These are tried AFTER MODEL_ID.
MODEL_FALLBACKS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]


def model_candidates() -> list[str]:
    """Primary model first, then fallbacks, with duplicates removed."""
    ordered = [MODEL_ID, *MODEL_FALLBACKS]
    unique: list[str] = []
    for model_id in ordered:
        if model_id and model_id not in unique:
            unique.append(model_id)
    return unique

# Lower temperature keeps tutor answers focused and repeatable.
TEMPERATURE = 0.3

# --- Retry policy (transient 503 / UNAVAILABLE errors) ----------------------
RETRY_MAX_ATTEMPTS = 5
# Delays grow exponentially: 1s, 2s, 4s, 8s, ... (see src/llm.py).
RETRY_BASE_DELAY_SECONDS = 1.0

# Maximum time (seconds) to wait for one Gemini request before failing,
# so a hung request cannot freeze the UI.
REQUEST_TIMEOUT_SECONDS = 60

# --- Local storage ----------------------------------------------------------
# PROJECT_ROOT points at the folder that contains this "src" package.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
PROGRESS_FILE = DATA_DIR / "progress.json"

# --- Languages --------------------------------------------------------------
# Only these two languages are supported. The user picks one manually;
# there is no automatic detection.
SUPPORTED_LANGUAGES = ["English", "Roman Urdu"]
DEFAULT_LANGUAGE = "English"

# --- Input validation -------------------------------------------------------
# User messages longer than this are rejected before any LLM call.
MAX_INPUT_CHARS = 2000