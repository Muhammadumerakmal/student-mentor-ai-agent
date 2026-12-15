"""Tests for src/config.py (Milestone 1 / T1.2). Offline only."""

from src import config


def test_default_language_is_supported():
    assert config.DEFAULT_LANGUAGE in config.SUPPORTED_LANGUAGES


def test_exactly_two_supported_languages():
    # SPEC: only English and Roman Urdu are supported.
    assert config.SUPPORTED_LANGUAGES == ["English", "Roman Urdu"]


def test_progress_file_lives_in_data_dir():
    assert config.PROGRESS_FILE.is_absolute()
    assert config.PROGRESS_FILE.parent == config.DATA_DIR
    assert config.PROGRESS_FILE.name == "progress.json"


def test_retry_settings_are_sane():
    assert config.RETRY_MAX_ATTEMPTS >= 1
    assert config.RETRY_BASE_DELAY_SECONDS > 0


def test_max_input_chars_is_positive():
    assert config.MAX_INPUT_CHARS > 0


def test_model_id_is_a_non_empty_string():
    # Placeholder is fine for Milestone 1; it must still be usable as a string.
    assert isinstance(config.MODEL_ID, str)
    assert config.MODEL_ID.strip() != ""