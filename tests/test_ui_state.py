"""Offline tests for Milestone 2 UI wiring.

A tiny fake ``streamlit`` module is injected so these tests never need a
running Streamlit server or any network. They cover the only non-trivial UI
logic: session-state defaults, the manual language selector, and the
"New conversation" placeholder, plus that every panel exposes render().
"""

import importlib
import sys
import types

PANEL_MODULES = [
    "chat",
    "calculator_panel",
    "quiz_panel",
    "planner_panel",
    "progress_panel",
]


class _FakeSidebar:
    """Context manager stand-in for ``with st.sidebar:``."""

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


def _make_fake_streamlit(selected_language="English", button_clicked=False):
    """Build a minimal fake ``streamlit`` module."""
    fake = types.ModuleType("streamlit")
    fake.session_state = {}
    fake.sidebar = _FakeSidebar()
    fake.selectbox = lambda label, options, index=0, **kwargs: selected_language
    fake.button = lambda label, **kwargs: button_clicked
    # Panels use @st.cache_resource at import time; make it a passthrough.
    fake.cache_resource = lambda func=None, **kwargs: func if func else (lambda f: f)
    # Display-only calls are no-ops in tests.
    for name in (
        "header",
        "caption",
        "info",
        "warning",
        "subheader",
        "title",
        "set_page_config",
    ):
        setattr(fake, name, lambda *args, **kwargs: None)
    return fake


def _application_modules():
    return {"src.ui.sidebar"} | {f"src.ui.{name}" for name in PANEL_MODULES}


def _use_fake_streamlit(fake):
    """Install the fake and drop cached app modules; return the original."""
    original = sys.modules.get("streamlit")
    sys.modules["streamlit"] = fake
    for name in _application_modules():
        sys.modules.pop(name, None)
    return original


def _restore_streamlit(original):
    for name in _application_modules():
        sys.modules.pop(name, None)
    if original is None:
        sys.modules.pop("streamlit", None)
    else:
        sys.modules["streamlit"] = original


def test_init_session_state_sets_defaults():
    fake = _make_fake_streamlit()
    original = _use_fake_streamlit(fake)
    try:
        sidebar = importlib.import_module("src.ui.sidebar")
        sidebar.init_session_state()
        assert fake.session_state["language"] == "English"
        assert isinstance(fake.session_state["thread_id"], str)
        assert fake.session_state["thread_id"] != ""
        assert fake.session_state["messages"] == []
    finally:
        _restore_streamlit(original)


def test_init_session_state_keeps_existing_values():
    fake = _make_fake_streamlit()
    fake.session_state["language"] = "Roman Urdu"
    fake.session_state["thread_id"] = "fixed-thread"
    original = _use_fake_streamlit(fake)
    try:
        sidebar = importlib.import_module("src.ui.sidebar")
        sidebar.init_session_state()
        assert fake.session_state["language"] == "Roman Urdu"
        assert fake.session_state["thread_id"] == "fixed-thread"
    finally:
        _restore_streamlit(original)


def test_language_selector_stores_selection():
    fake = _make_fake_streamlit(selected_language="Roman Urdu")
    fake.session_state["language"] = "English"
    original = _use_fake_streamlit(fake)
    try:
        sidebar = importlib.import_module("src.ui.sidebar")
        sidebar.render_language_selector()
        assert fake.session_state["language"] == "Roman Urdu"
    finally:
        _restore_streamlit(original)


def test_new_conversation_button_clears_messages_and_changes_thread():
    fake = _make_fake_streamlit(button_clicked=True)
    fake.session_state["messages"] = [{"role": "user", "content": "hi"}]
    fake.session_state["thread_id"] = "old-thread"
    original = _use_fake_streamlit(fake)
    try:
        sidebar = importlib.import_module("src.ui.sidebar")
        sidebar.render_new_conversation_button()
        assert fake.session_state["messages"] == []
        assert fake.session_state["thread_id"] != "old-thread"
        assert fake.session_state["thread_id"] != ""
    finally:
        _restore_streamlit(original)


def test_new_conversation_button_does_nothing_when_not_clicked():
    fake = _make_fake_streamlit(button_clicked=False)
    existing = [{"role": "user", "content": "keep me"}]
    fake.session_state["messages"] = existing
    original = _use_fake_streamlit(fake)
    try:
        sidebar = importlib.import_module("src.ui.sidebar")
        sidebar.render_new_conversation_button()
        assert fake.session_state["messages"] == existing
    finally:
        _restore_streamlit(original)


def test_ai_status_gives_helpful_note_when_key_missing(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    fake = _make_fake_streamlit()
    notes = []
    fake.info = lambda message, **kwargs: notes.append(message)
    original = _use_fake_streamlit(fake)
    try:
        sidebar = importlib.import_module("src.ui.sidebar")
        sidebar.render_ai_status()
        assert notes and "ask your teacher" in notes[0].lower()
    finally:
        _restore_streamlit(original)


def test_panels_expose_render_functions():
    fake = _make_fake_streamlit()
    original = _use_fake_streamlit(fake)
    try:
        for panel in PANEL_MODULES:
            module = importlib.import_module(f"src.ui.{panel}")
            assert callable(module.render), f"{panel}.render is not callable"
    finally:
        _restore_streamlit(original)
