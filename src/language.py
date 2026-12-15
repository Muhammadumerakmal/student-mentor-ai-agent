"""Language instructions for the AI.

The user picks a language manually (no detection). This module turns that
choice into a short system instruction that is added to every AI prompt.
"""

from src import config

# One instruction per supported language. Keep them short and explicit.
LANGUAGE_INSTRUCTIONS = {
    "English": "Reply only in clear, simple English.",
    "Roman Urdu": (
        "Reply only in Roman Urdu (Urdu written with English letters). "
        "Do not use Urdu script."
    ),
}


def instruction_for(language: str) -> str:
    """Return the system instruction for ``language``.

    Unknown languages fall back to English, which is also the default.
    """
    return LANGUAGE_INSTRUCTIONS.get(language, LANGUAGE_INSTRUCTIONS[config.DEFAULT_LANGUAGE])