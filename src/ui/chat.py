"""Mentor chat panel: streaming answers with short-term memory."""

import re

import streamlit as st

from src import graph as graph_module
from src import guardrails
from src import llm
from src import language as language_module
from src.validation import validate_user_input


_ARITHMETIC_INPUT = re.compile(r"[\d\s().+*/%\-]+\Z")
def _internal_instruction_reply(prompt: str, language: str) -> str | None:
    """Keep direct requests for hidden instructions out of the model context."""
    if guardrails.is_tool_inventory_request(prompt):
        return guardrails.tool_inventory_reply(language)
    if not guardrails.is_internal_instruction_request(prompt):
        return None
    return guardrails.refusal(language)


def _tool_redirect(prompt: str, language: str) -> str | None:
    """Redirect tool requests locally so they never incur a Gemini call."""
    expression = prompt.strip()
    lower = expression.lower()
    is_expression = (
        any(char.isdigit() for char in expression)
        and any(operator in expression for operator in "+-*/%")
        and bool(_ARITHMETIC_INPUT.fullmatch(expression))
    )

    if is_expression or re.search(
        r"\b(calculat\w*|solve|what is \d|multiply|divide|add|subtract)\b|"
        r"hisab|jama|taqseem|zarab|minus|plus",
        lower,
    ):
        feature = "Calculator"
    elif re.search(r"\b(quiz|quizzes|mcq|test me|question me)\b|quiz banao", lower):
        feature = "Quiz"
    elif re.search(r"\b(study plan|planner|plan my study|schedule)\b|study plan banao", lower):
        feature = "Planner"
    elif re.search(r"\b(progress|study log|log my study|track my study)\b|meri progress", lower):
        feature = "Progress"
    else:
        return None

    names = {
        "English": {
            "Calculator": "Calculator", "Quiz": "Quiz",
            "Planner": "Planner", "Progress": "Progress",
        },
        "Roman Urdu": {
            "Calculator": "Calculator", "Quiz": "Quiz",
            "Planner": "Planner", "Progress": "Progress",
        },
    }
    label = names.get(language, names["English"])[feature]
    if language == "Roman Urdu":
        return f"Is kaam ke liye **{label}** tab kholen."
    return f"Please open **{label}** above for this."


@st.cache_resource
def _get_mentor_graph():
    """Build the graph once per process.

    ``st.cache_resource`` keeps the same graph (and its in-memory checkpointer)
    across Streamlit reruns, but a restart creates a fresh one. That matches
    the "short-term memory only" requirement.
    """
    return graph_module.build_graph()


def render() -> None:
    st.subheader("Ask your mentor")

    if "messages" not in st.session_state:
        st.session_state["messages"] = []

    # Show the transcript so far.
    previous_user_requested_tools = False
    for message in st.session_state["messages"]:
        with st.chat_message(message["role"]):
            content = message["content"]
            if message["role"] == "user":
                previous_user_requested_tools = guardrails.is_tool_inventory_request(
                    content
                )
            elif message["role"] == "assistant":
                if previous_user_requested_tools:
                    content = guardrails.tool_inventory_reply(
                        st.session_state.get("language", "English")
                    )
                    message["content"] = content
                elif guardrails.is_prompt_disclosure(
                    content,
                    language_module.mentor_instruction_for(
                        st.session_state.get("language", "English")
                    ),
                ):
                    content = guardrails.refusal(
                        st.session_state.get("language", "English")
                    )
                    message["content"] = content
                previous_user_requested_tools = False
            st.markdown(content)

    prompt = st.chat_input("What would you like help with?")
    if prompt is None:
        return

    is_valid, cleaned = validate_user_input(prompt)
    if not is_valid:
        st.warning(cleaned)
        return

    st.session_state["messages"].append({"role": "user", "content": cleaned})
    with st.chat_message("user"):
        st.markdown(cleaned)

    with st.chat_message("assistant"):
        try:
            language = st.session_state["language"]
            answer = _internal_instruction_reply(cleaned, language)
            if answer is None:
                answer = _tool_redirect(cleaned, language)
            if answer is not None:
                st.markdown(answer)
            else:
                mentor_graph = _get_mentor_graph()
                token_stream = graph_module.stream_reply(
                    mentor_graph,
                    cleaned,
                    st.session_state["thread_id"],
                    st.session_state["language"],
                )
                answer = st.write_stream(token_stream)
        except llm.MissingAPIKeyError as error:
            st.error(str(error))
            return
        except Exception as error:
            st.error(llm.friendly_error_message(error))
            return

    if answer:
        st.session_state["messages"].append(
            {"role": "assistant", "content": answer}
        )
    else:
        st.warning("The mentor did not return an answer. Please try again.")
