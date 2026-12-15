"""Tests for src/language.py (no detection, only instruction mapping)."""

from src import language


def test_english_instruction_mentions_english():
    assert "English" in language.instruction_for("English")


def test_roman_urdu_instruction_mentions_roman_urdu():
    text = language.instruction_for("Roman Urdu")
    assert "Roman Urdu" in text


def test_instructions_are_distinct():
    assert language.instruction_for("English") != language.instruction_for("Roman Urdu")


def test_unknown_language_falls_back_to_english():
    assert language.instruction_for("French") == language.instruction_for("English")


def test_mentor_instruction_includes_persona_and_language():
    text = language.mentor_instruction_for("Roman Urdu")
    assert "mentor" in text.lower()
    assert "Roman Urdu" in text


def test_mentor_instruction_tells_it_not_to_name_the_company():
    text = language.mentor_instruction_for("English").lower()
    assert "company" in text or "model behind" in text