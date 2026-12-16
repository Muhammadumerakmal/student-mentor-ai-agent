"""Quiz panel: generate a quiz, answer it, and score it."""

import uuid

import streamlit as st

from src import language, llm, progress
from src.tools.quiz import QuizGenerationError, generate_quiz, score_quiz
from src.validation import validate_user_input


def render() -> None:
    selected_language = st.session_state.get("language", "English")
    st.subheader(language.ui_text("quiz_title", selected_language))
    st.caption(language.ui_text("quiz_hint", selected_language))

    topic = st.text_input(language.ui_text("quiz_topic", selected_language), placeholder="e.g. Fractions")
    if st.button(language.ui_text("make_quiz", selected_language)):
        is_valid, cleaned = validate_user_input(topic)
        if not is_valid:
            st.warning(cleaned)
        else:
            _generate_quiz(cleaned)

    quiz = st.session_state.get("quiz")
    if quiz is None:
        st.caption(language.ui_text("quiz_ready", selected_language))
        return

    st.markdown(f"**{language.ui_text('quiz_topic_label', selected_language)}:** {quiz.topic}")

    token = st.session_state.get("quiz_token", "quiz")
    answers = {}
    for index, question in enumerate(quiz.questions):
        answers[index] = st.radio(
            question.question,
            options=list(range(len(question.options))),
            format_func=lambda choice, options=question.options: options[choice],
            key=f"{token}-q{index}",
        )

    if st.button(language.ui_text("check_answers", selected_language)):
        score, total = score_quiz(quiz, answers)
        st.session_state["quiz_score"] = (score, total)
        try:
            progress.save_quiz_result(quiz.topic, score, total)
        except OSError:
            st.warning(language.ui_text("quiz_save_failed", selected_language))

    if st.session_state.get("quiz_score"):
        score, total = st.session_state["quiz_score"]
        st.success(language.ui_text("quiz_score", selected_language).format(score=score, total=total))


def _generate_quiz(topic: str) -> None:
    """Ask the AI for a quiz and store it in session state."""
    st.session_state.pop("quiz", None)
    st.session_state.pop("quiz_score", None)
    try:
        preview = st.empty()
        selected_language = st.session_state.get("language", "English")
        preview.caption(language.ui_text("quiz_ready", selected_language))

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

        with st.spinner(language.ui_text("quiz_wait", selected_language)):
            quiz = generate_quiz(
                topic,
                selected_language,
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
