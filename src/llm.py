"""Gemini access through LangChain, plus retry and friendly-error helpers.

This is the ONLY place that knows how to create the model or read the API key.
Nothing here ever prints or logs the key.
"""

from __future__ import annotations

import os
import time
from typing import Callable

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

from src import config

# Read .env once when this module is imported.
load_dotenv()


class MissingAPIKeyError(RuntimeError):
    """Raised when GOOGLE_API_KEY is not configured."""


def get_api_key() -> str:
    """Return the Gemini API key, or raise a clear, key-free error."""
    key = os.getenv("GOOGLE_API_KEY")
    if not key:
        raise MissingAPIKeyError(
            "No Gemini API key found. Add GOOGLE_API_KEY to your .env file "
            "(copy .env.example as a starting point)."
        )
    return key


def get_model():
    """Create the Gemini chat model described by config."""
    return init_chat_model(
        f"google_genai:{config.MODEL_ID}",
        api_key=get_api_key(),
        temperature=config.TEMPERATURE,
        # Fail instead of hanging, and let our own retry helper decide how
        # many attempts to make (avoids multiplying retries).
        timeout=config.REQUEST_TIMEOUT_SECONDS,
        max_retries=0,
    )


def is_retryable(error: Exception) -> bool:
    """Return True for transient provider problems worth retrying."""
    text = str(error).lower()
    markers = (
        "503",
        "unavailable",
        "429",
        "rate limit",
        "rate_limit",
        "quota",
        "timeout",
        "deadline",
        "temporarily",
    )
    return any(marker in text for marker in markers)


def friendly_error_message(error: Exception) -> str:
    """Turn an exception into a short, safe message for the UI."""
    if isinstance(error, MissingAPIKeyError):
        return str(error)

    text = str(error).lower()

    # Daily free-tier quota is exhausted: retrying will not help today.
    if "quota" in text or "resource_exhausted" in text:
        return (
            "The AI quota is used up right now. Please try again later, or set "
            "GEMINI_MODEL_ID in .env to another model."
        )

    # The agent hit its tool-call/step limit.
    if "recursion" in text:
        return "The assistant took too many steps. Please rephrase your question."

    if is_retryable(error):
        return "The AI service is busy right now. Please try again in a moment."
    return "Something went wrong while contacting the AI. Please try again."


def invoke_with_retry(
    runnable,
    payload,
    sleep_func: Callable[[float], None] = time.sleep,
):
    """Call ``runnable.invoke(payload)`` with exponential backoff.

    Only transient errors are retried. ``sleep_func`` is injectable so tests
    can run instantly instead of really sleeping.
    """
    attempts = config.RETRY_MAX_ATTEMPTS
    last_error: Exception | None = None

    for attempt in range(attempts):
        try:
            return runnable.invoke(payload)
        except Exception as error:  # classify below
            last_error = error
            if not is_retryable(error) or attempt == attempts - 1:
                raise
            delay = config.RETRY_BASE_DELAY_SECONDS * (2 ** attempt)
            sleep_func(delay)

    # Unreachable because the loop either returns or raises, but keeps type
    # checkers happy.
    raise RuntimeError("Retry loop exited unexpectedly") from last_error