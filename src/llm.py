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
            "Your mentor isn't ready yet. Please ask your teacher for help."
        )
    return key


def _create_model(model_id: str):
    return init_chat_model(
        f"google_genai:{model_id}",
        api_key=get_api_key(),
        temperature=config.TEMPERATURE,
        # Fail instead of hanging, and let our own retry helper decide how
        # many attempts to make (avoids multiplying retries).
        timeout=config.REQUEST_TIMEOUT_SECONDS,
        max_retries=0,
    )


def get_model():
    """Create the primary Gemini chat model."""
    return _create_model(config.MODEL_ID)


def get_models():
    """Create one model per candidate: primary first, then fallbacks."""
    return [_create_model(model_id) for model_id in config.model_candidates()]


def is_retryable(error: Exception) -> bool:
    """Return True for transient provider problems worth retrying."""
    text = str(error).lower()
    markers = (
        "503",
        "unavailable",
        "overloaded",
        "high demand",
        "429",
        "rate limit",
        "rate_limit",
        "quota",
        "resource_exhausted",
        "timeout",
        "timed out",
        "deadline",
        "temporarily",
        "connect",
        "connection",
        "getaddrinfo",
        "network",
    )
    return any(marker in text for marker in markers)


def friendly_error_message(error: Exception) -> str:
    """Turn an exception into a short, safe message for the UI."""
    if isinstance(error, MissingAPIKeyError):
        return str(error)

    text = str(error).lower()

    # API-side usage limits can be daily quotas or short rate windows.
    if "quota" in text or "resource_exhausted" in text:
        return (
            "Your mentor is taking a break right now. Please try again later."
        )
    if any(marker in text for marker in (
        "api_key_invalid", "invalid api key", "api key not valid",
        "api has not been used", "api is disabled", "service disabled",
        "unauthorized", "401"
    )):
        return "Your mentor isn't ready yet. Please ask your teacher for help."
    if any(marker in text for marker in (
        "permission_denied", "permission denied", "billing", "403"
    )):
        return "Your mentor is temporarily unavailable. Please ask your teacher for help."
    if any(marker in text for marker in ("model_not_found", "model not found", "404")):
        return "Your mentor is unavailable right now. Please try again later."
    if "429" in text or "rate limit" in text or "rate_limit" in text:
        return "Your mentor is busy right now. Please wait a moment and try again."
    if "safety" in text or "blocked by" in text:
        return "I couldn't help with that request. Please try asking another way."

    # The agent hit its tool-call/step limit.
    if "recursion" in text:
        return "Your mentor got stuck on that. Please try asking in a different way."

    if is_retryable(error):
        return "Your mentor is busy right now. Please try again in a moment."
    return "Something went wrong. Please try again in a moment."


def invoke_with_retry(
    runnable,
    payload,
    sleep_func: Callable[[float], None] = time.sleep,
    attempts: int | None = None,
):
    """Call ``runnable.invoke(payload)`` with exponential backoff.

    Only transient errors are retried. ``sleep_func`` is injectable so tests
    can run instantly instead of really sleeping.
    """
    attempts = attempts or config.RETRY_MAX_ATTEMPTS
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
    # checkers happy.4
    raise RuntimeError("Retry loop exited unexpectedly") from last_error


def invoke_with_fallback(
    runnables,
    payload,
    sleep_func: Callable[[float], None] = time.sleep,
):
    """Try each runnable in order and return the first success.

    A single runnable gets the full retry budget. When several are given, each
    gets one attempt so a dead/overloaded model fails over quickly to the next.
    """
    runnables = list(runnables)
    per_model_attempts = config.RETRY_MAX_ATTEMPTS if len(runnables) == 1 else 1

    last_error: Exception | None = None
    for runnable in runnables:
        try:
            return invoke_with_retry(
                runnable, payload, sleep_func, attempts=per_model_attempts
            )
        except Exception as error:
            last_error = error

    if last_error is not None:
        raise last_error
    raise RuntimeError("No models were available")


def stream_with_fallback(
    runnables,
    payload,
    on_chunk: Callable[[object], None] | None = None,
    sleep_func: Callable[[float], None] = time.sleep,
):
    """Stream structured outputs, retrying/failing over on transient errors.

    The returned value is the last complete parsed result. Runnables without a
    ``stream`` method retain compatibility through their ``invoke`` method.
    """
    runnables = list(runnables)
    per_model_attempts = config.RETRY_MAX_ATTEMPTS if len(runnables) == 1 else 1
    last_error: Exception | None = None

    for runnable in runnables:
        for attempt in range(per_model_attempts):
            try:
                stream = getattr(runnable, "stream", None)
                if not callable(stream):
                    result = runnable.invoke(payload)
                    if on_chunk is not None:
                        on_chunk(result)
                    return result

                result = None
                for chunk in stream(payload):
                    result = chunk
                    if on_chunk is not None:
                        on_chunk(chunk)
                if result is None:
                    raise RuntimeError("The AI returned an empty stream.")
                return result
            except Exception as error:
                last_error = error
                if not is_retryable(error) or attempt == per_model_attempts - 1:
                    break
                delay = config.RETRY_BASE_DELAY_SECONDS * (2 ** attempt)
                sleep_func(delay)

    if last_error is not None:
        raise last_error
    raise RuntimeError("No models were available")
