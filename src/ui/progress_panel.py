"""Progress panel: show quiz scores and completed study tasks."""

import streamlit as st

from src import language, progress


def render() -> None:
    selected_language = st.session_state.get("language", "English")
    st.subheader(language.ui_text("progress_title", selected_language))

    try:
        data = progress.load()
    except Exception:
        st.error(language.ui_text("progress_load_failed", selected_language))
        return

    quiz_results = data.get("quiz_results", [])
    completed_tasks = data.get("completed_tasks", [])

    if not quiz_results and not completed_tasks:
        st.info(language.ui_text("progress_empty", selected_language))
        return

    st.markdown(f"### {language.ui_text('quiz_results', selected_language)}")
    if quiz_results:
        st.table(
            [
                {
                    language.ui_text("topic_column", selected_language): row.get("topic", "?"),
                    language.ui_text("score_column", selected_language): f"{row.get('score', 0)} / {row.get('total', 0)}",
                    language.ui_text("date_column", selected_language): row.get("timestamp", ""),
                }
                for row in quiz_results
            ]
        )
    else:
        st.caption(language.ui_text("no_quiz_results", selected_language))

    st.markdown(f"### {language.ui_text('completed_tasks', selected_language)}")
    if completed_tasks:
        st.table(
            [
                {
                    language.ui_text("task_column", selected_language): row.get("title") or "Study task",
                    language.ui_text("date_column", selected_language): row.get("completed_at", ""),
                }
                for row in completed_tasks
            ]
        )
    else:
        st.caption(language.ui_text("no_completed_tasks", selected_language))
