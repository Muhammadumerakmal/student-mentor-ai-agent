"""Headless smoke test for the Streamlit app (Milestone 2).

Uses Streamlit's built-in ``AppTest`` to execute ``app.py`` without a server.
No network or API key is required.
"""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def _run_app():
    return AppTest.from_file(str(APP_PATH), default_timeout=30).run()


def test_app_runs_without_exceptions():
    app = _run_app()
    assert not app.exception, [str(e.value) for e in app.exception]


def test_app_renders_five_tabs():
    app = _run_app()
    assert len(app.tabs) == 5


def test_sidebar_has_language_selector_and_new_conversation_button():
    app = _run_app()
    assert [box.label for box in app.selectbox] == ["Reply language"]
    assert "Start a new chat" in [button.label for button in app.button]


def test_session_state_defaults_after_run():
    app = _run_app()
    assert app.session_state["language"] == "English"
    assert isinstance(app.session_state["thread_id"], str)
    assert app.session_state["thread_id"] != ""
    assert app.session_state["messages"] == []
