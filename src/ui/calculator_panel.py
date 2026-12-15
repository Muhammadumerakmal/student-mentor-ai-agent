"""Standalone calculator panel (safe AST evaluator, no AI needed)."""

import streamlit as st

from src.tools.calculator import CalculatorError, format_result, safe_evaluate
from src.validation import validate_user_input


def render() -> None:
    st.subheader("Calculator")
    st.caption("Simple arithmetic only: + - * / // % ** and parentheses.")

    expression = st.text_input(
        "Expression",
        placeholder="e.g. (12 + 8) * 3 / 4",
    )

    if st.button("Calculate"):
        is_valid, cleaned = validate_user_input(expression)
        if not is_valid:
            st.warning(cleaned)
            return

        try:
            value = safe_evaluate(cleaned)
        except CalculatorError as error:
            st.error(str(error))
            return

        st.success(f"Result: {format_result(value)}")