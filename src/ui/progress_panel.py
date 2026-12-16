"""Progress panel: show quiz scores and completed study tasks."""

import streamlit as st

from src import progress


def render() -> None:
    st.subheader("Your progress")

    try:
        data = progress.load()
    except Exception:
        st.error("We couldn't load your progress right now. Please try again later.")
        return

    quiz_results = data.get("quiz_results", [])
    completed_tasks = data.get("completed_tasks", [])

    if not quiz_results and not completed_tasks:
        st.info("Your progress will show here after you finish a quiz or study task.")
        return

    st.markdown("### Quiz results")
    if quiz_results:
        st.table(
            [
                {
                    "Topic": row.get("topic", "?"),
                    "Score": f"{row.get('score', 0)} / {row.get('total', 0)}",
                    "Date": row.get("timestamp", ""),
                }
                for row in quiz_results
            ]
        )
    else:
        st.caption("No quiz results yet.")

    st.markdown("### Study steps you finished")
    if completed_tasks:
        st.table(
            [
                {
                    "Task": row.get("title") or "Study task",
                    "Date": row.get("completed_at", ""),
                }
                for row in completed_tasks
            ]
        )
    else:
        st.caption("No finished study steps yet.")
