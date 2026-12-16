"""Quiz panel: generate a quiz, answer it, and score it."""

import re
import uuid

import streamlit as st

from src import guardrails, llm, progress
from src.tools.quiz import QuizGenerationError, generate_quiz, score_quiz
from src.validation import validate_user_input


def render() -> None:
    st.subheader("Quiz")
    st.caption(
        "Use this tab when you want practice questions on a subject. "
        "For an explanation, a misconception, or advice, ask your Mentor instead."
    )

    topic = st.text_input("Subject to practice", placeholder="e.g. Fractions")
    if st.button("Generate quiz"):
        is_valid, cleaned = validate_user_input(topic)
        if not is_valid:
            st.warning(cleaned)
        elif guardrails.is_internal_instruction_request(cleaned):
            st.info(guardrails.refusal(st.session_state.get("language", "English")))
        elif _looks_like_mentor_question(cleaned):
            st.info(
                "This tab only creates quizzes. For an explanation or advice, "
                "please ask your question in the Mentor tab."
            )
        else:
            _generate_quiz(cleaned)

    quiz = st.session_state.get("quiz")
    if quiz is None:
        st.caption("Generate a quiz to begin.")
        return

    st.markdown(f"**Topic:** {quiz.topic}")

    token = st.session_state.get("quiz_token", "quiz")
    answers = {}
    for index, question in enumerate(quiz.questions):
        answers[index] = st.radio(
            question.question,
            options=list(range(len(question.options))),
            format_func=lambda choice, options=question.options: options[choice],
            key=f"{token}-q{index}",
        )

    if st.button("Submit answers"):
        score, total = score_quiz(quiz, answers)
        st.session_state["quiz_score"] = (score, total)
        try:
            progress.save_quiz_result(quiz.topic, score, total)
        except OSError:
            st.warning("Your score could not be saved, but it is shown below.")

    if st.session_state.get("quiz_score"):
        score, total = st.session_state["quiz_score"]
        st.success(f"Score: {score} / {total}")


def _looks_like_mentor_question(text: str) -> bool:
    """Catch full questions or long requests that were entered as quiz topics."""
    cleaned = text.strip()
    explicitly_requests_quiz = re.search(
        r"\b(quiz|quizzes|test|mcq)\b", cleaned, re.IGNORECASE
    )
    return not explicitly_requests_quiz and (
        len(cleaned) > 100 or bool(re.search(r"[?？]", cleaned))
    )


def _generate_quiz(topic: str) -> None:
    """Ask the AI for a quiz and store it in session state."""
    try:
        with st.spinner("Generating quiz..."):
            quiz = generate_quiz(
                topic, st.session_state.get("language", "English")
            )
    except llm.MissingAPIKeyError as error:
        st.error(str(error))
        return
    except QuizGenerationError as error:
        st.error(str(error))
        return
    except Exception as error:
        st.error(llm.friendly_error_message(error))
        return

    st.session_state["quiz"] = quiz
    st.session_state["quiz_score"] = None
    st.session_state["quiz_token"] = uuid.uuid4().hex
