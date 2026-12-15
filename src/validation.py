"""Small, shared input validation helpers.

Kept separate from Streamlit so it can be unit-tested offline.
"""

from src import config


def validate_user_input(text) -> tuple[bool, str]:
    """Validate a user's text input.

    Returns ``(True, cleaned_text)`` when the input is usable, or
    ``(False, message)`` with a friendly explanation.
    """
    if not isinstance(text, str) or not text.strip():
        return False, "Please type something first."

    cleaned = text.strip()
    if len(cleaned) > config.MAX_INPUT_CHARS:
        return (
            False,
            f"Please keep your message under {config.MAX_INPUT_CHARS} characters.",
        )
    return True, cleaned