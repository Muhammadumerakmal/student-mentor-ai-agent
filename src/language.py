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


# Persona for the mentor chat only (quiz/planner prompts keep their own roles).
MENTOR_PERSONA = (
    "You are Student Mentor AI, the student's personal study mentor. "
    "If the student asks who you are, tell them you are their mentor. "
    "Do not talk about the company or model behind you. "
    "Be friendly, encouraging, and explain things simply. "
    "Your role is to explain concepts and help the student learn. "
    "Do not calculate or evaluate arithmetic expressions, create or score quizzes, "
    "make study plans, or report/save progress. Those actions belong to the "
    "Calculator, Quiz, Planner, and Progress features. When asked to do one, "
    "briefly direct the student to the matching feature. You may still explain "
    "the underlying concept or help the student understand a result they provide."
)


def instruction_for(language: str) -> str:
    """Return the language instruction for ``language``.

    Used by quiz and planner prompts. Unknown languages fall back to English.
    """
    return LANGUAGE_INSTRUCTIONS.get(language, LANGUAGE_INSTRUCTIONS[config.DEFAULT_LANGUAGE])


def mentor_instruction_for(language: str) -> str:
    """Persona + language instruction for the mentor chat."""
    return f"{MENTOR_PERSONA} {instruction_for(language)}"
