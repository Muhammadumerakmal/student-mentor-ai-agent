"""Student Mentor AI — Streamlit entry point.

Run with:
    streamlit run app.py

Milestone 2 builds the page shell: a sidebar (language selector and a
"New conversation" control) plus five tab panels. The panels are
placeholders until their features are implemented in later milestones.
"""

import streamlit as st

from src.ui import (
    calculator_panel,
    chat,
    planner_panel,
    progress_panel,
    quiz_panel,
    sidebar,
)
from src import language


def main() -> None:
    """Configure the page and render every panel."""
    st.set_page_config(
        page_title="Student Mentor AI",
        page_icon="🎓",
        layout="wide",
    )
    st.title("🎓 Student Mentor AI")
    # Create the session keys the app relies on before anything renders.
    sidebar.init_session_state()
    sidebar.render_sidebar()
    selected_language = st.session_state["language"]
    st.caption(language.ui_text("app_caption", selected_language))

    mentor_tab, calc_tab, quiz_tab, planner_tab, progress_tab = st.tabs(
        [language.ui_text(key, selected_language) for key in (
            "mentor_tab", "calculator_tab", "quiz_tab", "planner_tab", "progress_tab"
        )]
    )

    with mentor_tab:
        chat.render()
    with calc_tab:
        calculator_panel.render()
    with quiz_tab:
        quiz_panel.render()
    with planner_tab:
        planner_panel.render()
    with progress_tab:
        progress_panel.render()


if __name__ == "__main__":
    main()
