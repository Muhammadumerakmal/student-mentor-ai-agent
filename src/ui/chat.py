"""Mentor chat panel: streaming answers with short-term memory."""

import streamlit as st

from src import graph as graph_module
from src import llm
from src.validation import validate_user_input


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
    for message in st.session_state["messages"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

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
