"""Quiz panel: generate a quiz, answer it, and score it."""

import re
import uuid

import streamlit as st

from src import guardrails, llm, progress
from src.tools.quiz import QuizGenerationError, generate_quiz, score_quiz
from src.validation import validate_user_input


def render() -> None:
    st.subheader("Practice with a quiz")
    st.caption(
        "Choose a subject to practice. For explanations or advice, ask your mentor."
    )

    topic = st.text_input("What would you like to practice?", placeholder="e.g. Fractions")
    if st.button("Make my quiz"):
        is_valid, cleaned = validate_user_input(topic)
        if not is_valid:
            st.warning(cleaned)
        elif guardrails.is_internal_instruction_request(cleaned):
            st.info(guardrails.refusal(st.session_state.get("language", "English")))
        elif guardrails.is_tool_inventory_request(cleaned):
            st.info(guardrails.tool_inventory_reply(st.session_state.get("language", "English")))
        elif _looks_like_mentor_question(cleaned):
            st.info(
                "This page makes practice questions. For an explanation or advice, "
                "please ask your mentor."
            )
        else:
            _generate_quiz(cleaned)

    quiz = st.session_state.get("quiz")
    if quiz is None:
        st.caption("Choose a subject above, then select **Make my quiz** to begin.")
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

    if st.button("Check my answers"):
        score, total = score_quiz(quiz, answers)
        st.session_state["quiz_score"] = (score, total)
        try:
            progress.save_quiz_result(quiz.topic, score, total)
        except OSError:
            st.warning("Your score could not be saved, but it is shown below.")

    if st.session_state.get("quiz_score"):
        score, total = st.session_state["quiz_score"]
        st.success(f"You got {score} out of {total} questions right!")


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
    st.session_state.pop("quiz", None)
    st.session_state.pop("quiz_score", None)
    try:
        preview = st.empty()
        preview.caption(
            "Your questions will show up here. Answers stay hidden until you finish."
        )

        def show_partial_quiz(partial) -> None:
            questions = (
                partial.get("questions")
                if isinstance(partial, dict)
                else getattr(partial, "questions", None)
            )
            if not questions:
                return
            rendered = []
            for question in questions:
                if isinstance(question, dict):
                    question_text = question.get("question")
                    options = question.get("options")
                else:
                    question_text = question.question
                    options = question.options
                if not isinstance(question_text, str) or not question_text.strip():
                    continue
                if (
                    not isinstance(options, list)
                    or len(options) != 4
                    or not all(isinstance(option, str) and option.strip() for option in options)
                ):
                    continue
                index = len(rendered) + 1
                lines = [f"**Question {index}:** {question_text}"]
                lines.extend(f"- {option}" for option in options if isinstance(option, str))
                rendered.append("\n".join(lines))
            if rendered:
                preview.markdown("\n\n".join(rendered))

        with st.spinner("Generating quiz..."):
            quiz = generate_quiz(
                topic,
                st.session_state.get("language", "English"),
                on_update=show_partial_quiz,
            )
    except llm.MissingAPIKeyError as error:
        preview.empty()
        st.error(str(error))
        return
    except QuizGenerationError as error:
        preview.empty()
        st.error(str(error))
        return
    except Exception as error:
        preview.empty()
        st.error(llm.friendly_error_message(error))
        return

    preview.empty()
    st.session_state["quiz"] = quiz
    st.session_state["quiz_score"] = None
    st.session_state["quiz_token"] = uuid.uuid4().hex
