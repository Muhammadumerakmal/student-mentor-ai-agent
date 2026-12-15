"""Sidebar controls for Student Mentor AI.

Milestone 2 responsibilities:
- create the default session-state keys,
- render the manual language selector,
- render the "New conversation" control.

The selected language is stored but is not yet sent to any prompt
(that happens in Milestone 4). The "New conversation" button clears the
transcript; resetting the actual thread id arrives in Milestone 5 (T5.2).
"""

import uuid

import streamlit as st

from src import config, llm


def init_session_state() -> None:
    """Create session keys with safe defaults, without overwriting values."""
    if "language" not in st.session_state:
        st.session_state["language"] = config.DEFAULT_LANGUAGE
    if "thread_id" not in st.session_state:
        st.session_state["thread_id"] = str(uuid.uuid4())
    if "messages" not in st.session_state:
        st.session_state["messages"] = []


def render_sidebar() -> None:
    """Draw the whole sidebar."""
    with st.sidebar:
        st.header("Settings")
        render_language_selector()
        render_new_conversation_button()
        render_ai_status()
        st.caption("Student Mentor AI — English / Roman Urdu")


def render_ai_status() -> None:
    """Show which model is active and warn if the API key is missing.

    The key itself is never displayed.
    """
    st.caption(f"Model: {config.MODEL_ID}")
    try:
        llm.get_api_key()
    except llm.MissingAPIKeyError:
        st.warning("AI features need GOOGLE_API_KEY in .env.")


def render_language_selector() -> None:
    """Manual language choice. There is no automatic detection."""
    languages = config.SUPPORTED_LANGUAGES
    if "language" in st.session_state:
        current = st.session_state["language"]
    else:
        current = config.DEFAULT_LANGUAGE
    index = languages.index(current) if current in languages else 0

    selected = st.selectbox("Language", options=languages, index=index)
    st.session_state["language"] = selected


def render_new_conversation_button() -> None:
    """Start a fresh conversation.

    A new ``thread_id`` gives the checkpointer a clean memory slot, and the
    transcript is cleared so the UI matches.
    """
    if st.button("New conversation"):
        st.session_state["messages"] = []
        st.session_state["thread_id"] = str(uuid.uuid4())