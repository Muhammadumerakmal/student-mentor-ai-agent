"""Standalone calculator panel (safe AST evaluator, no AI needed)."""

import streamlit as st

from src import guardrails, language, llm
from src.tools.calculator import CalculatorError, format_result, safe_evaluate
from src.validation import validate_user_input


def render() -> None:
    selected_language = st.session_state.get("language", "English")
    st.subheader(language.ui_text("calculator_tab", selected_language))
    st.caption(language.ui_text("calculator_hint", selected_language))

    expression = st.text_input(
        language.ui_text("math_problem", selected_language),
        placeholder="e.g. (12 + 8) * 3 / 4",
    )

    if st.button(language.ui_text("calculate", selected_language)):
        is_valid, cleaned = validate_user_input(expression)
        if not is_valid:
            st.warning(cleaned)
            return

        try:
            verdict = guardrails.review(
                llm.get_model(),
                "input",
                cleaned,
                language_name=selected_language,
                task_context="evaluating a student math expression",
            )
        except llm.MissingAPIKeyError as error:
            st.error(str(error))
            return
        except guardrails.GuardrailReviewError:
            st.error(guardrails.review_message(selected_language))
            return

        if verdict.verdict != "ALLOW":
            message = (
                guardrails.blocked_message(selected_language)
                if verdict.verdict == "BLOCK"
                else guardrails.uncertain_message(selected_language)
            )
            st.warning(message)
            return

        try:
            value = safe_evaluate(cleaned)
        except CalculatorError as error:
            st.error(str(error))
            return

        st.success(f"{language.ui_text('result', selected_language)}: {format_result(value)}")
