"""Retry and error-message tests for src/llm.py. Offline, with a fake runnable."""

import pytest

from src import config, llm


class FlakyRunnable:
    """Fails a given number of times, then succeeds."""

    def __init__(self, failures, error):
        self.failures = failures
        self.error = error
        self.calls = 0

    def invoke(self, payload):
        self.calls += 1
        if self.calls <= self.failures:
            raise self.error
        return "ok"


def test_retryable_503_is_retried_with_backoff():
    sleeps = []
    runnable = FlakyRunnable(2, RuntimeError("503 Service Unavailable"))

    result = llm.invoke_with_retry(runnable, "x", sleep_func=sleeps.append)

    assert result == "ok"
    assert runnable.calls == 3
    assert sleeps == [config.RETRY_BASE_DELAY_SECONDS, config.RETRY_BASE_DELAY_SECONDS * 2]


def test_non_retryable_error_raises_immediately():
    runnable = FlakyRunnable(1, RuntimeError("401 unauthorized"))

    with pytest.raises(RuntimeError):
        llm.invoke_with_retry(runnable, "x", sleep_func=lambda delay: None)

    assert runnable.calls == 1


def test_retries_are_exhausted_then_error_raised():
    runnable = FlakyRunnable(99, RuntimeError("503 busy"))

    with pytest.raises(RuntimeError):
        llm.invoke_with_retry(runnable, "x", sleep_func=lambda delay: None)

    assert runnable.calls == config.RETRY_MAX_ATTEMPTS


def test_missing_key_raises(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    with pytest.raises(llm.MissingAPIKeyError):
        llm.get_api_key()


def test_friendly_message_for_busy_service():
    message = llm.friendly_error_message(RuntimeError("503"))
    assert "busy" in message.lower()


def test_friendly_message_for_unknown_error_is_generic():
    message = llm.friendly_error_message(ValueError("weird"))
    assert "went wrong" in message.lower()


def test_friendly_message_for_quota_is_specific():
    message = llm.friendly_error_message(
        RuntimeError("429 RESOURCE_EXHAUSTED: quota exceeded")
    )
    assert "limit" in message.lower()


def test_friendly_message_for_recursion_limit():
    message = llm.friendly_error_message(
        RuntimeError("GraphRecursionError: recursion limit reached")
    )
    assert "rephrase" in message.lower() or "steps" in message.lower()