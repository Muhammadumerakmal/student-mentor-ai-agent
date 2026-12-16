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

from src import config, language, llm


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
        selected = st.session_state.get("language", config.DEFAULT_LANGUAGE)
        st.header(language.ui_text("study_space", selected))
        render_language_selector()
        render_new_conversation_button()
        render_ai_status()


def render_ai_status() -> None:
    """Only show a helpful note when the mentor needs setup."""
    try:
        llm.get_api_key()
    except llm.MissingAPIKeyError:
        selected = st.session_state.get("language", config.DEFAULT_LANGUAGE)
        st.info(language.ui_text("ai_setup", selected))


def render_language_selector() -> None:
    """Manual language choice. There is no automatic detection."""
    languages = config.SUPPORTED_LANGUAGES
    if "language" in st.session_state:
        current = st.session_state["language"]
    else:
        current = config.DEFAULT_LANGUAGE
    index = languages.index(current) if current in languages else 0

    selected = st.selectbox(
        language.ui_text("reply_language", current), options=languages, index=index
    )
    st.session_state["language"] = selected


def render_new_conversation_button() -> None:
    """Start a fresh conversation.

    A new ``thread_id`` gives the checkpointer a clean memory slot, and the
    transcript is cleared so the UI matches.
    """
    button_label = language.ui_text(
        "new_chat", st.session_state.get("language", config.DEFAULT_LANGUAGE)
    )
    if st.button(button_label):
        st.session_state["messages"] = []
        st.session_state["thread_id"] = str(uuid.uuid4())
