"""Checks that requirements.txt is well formed (Milestone 1 / T1.1)."""

import re
from pathlib import Path

REQUIREMENTS = Path(__file__).resolve().parent.parent / "requirements.txt"
PIN_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+==[^\s=]+$")


def test_requirements_file_exists():
    assert REQUIREMENTS.is_file()


def test_every_line_is_a_pinned_requirement():
    lines = [
        line.strip()
        for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    assert lines, "requirements.txt should list at least one dependency"
    for line in lines:
        assert PIN_PATTERN.match(line), f"Not a pinned requirement: {line!r}"


def test_expected_packages_present():
    text = REQUIREMENTS.read_text(encoding="utf-8")
    for package in [
        "streamlit==",
        "pytest==",
        "langchain==",
        "langchain-google-genai==",
        "langgraph==",
        "langgraph-checkpoint==",
        "pydantic==",
        "python-dotenv==",
    ]:
        assert package in text, f"Missing dependency: {package}"