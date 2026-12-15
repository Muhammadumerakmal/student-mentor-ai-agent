"""Tests for src/validation.py. Offline only."""

from src import config, validation


def test_empty_string_rejected():
    ok, _ = validation.validate_user_input("   ")
    assert ok is False


def test_none_rejected():
    ok, _ = validation.validate_user_input(None)
    assert ok is False


def test_valid_input_is_trimmed():
    ok, cleaned = validation.validate_user_input("  hello  ")
    assert ok is True
    assert cleaned == "hello"


def test_oversized_input_rejected():
    ok, _ = validation.validate_user_input("x" * (config.MAX_INPUT_CHARS + 1))
    assert ok is False


def test_exact_max_length_allowed():
    ok, _ = validation.validate_user_input("x" * config.MAX_INPUT_CHARS)
    assert ok is True