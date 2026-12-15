"""Progress panel: show quiz scores and completed study tasks."""

import streamlit as st

from src import progress


def render() -> None:
    st.subheader("Progress")

    try:
        data = progress.load()
    except Exception:
        st.error("Could not read your progress file.")
        return

    quiz_results = data.get("quiz_results", [])
    completed_tasks = data.get("completed_tasks", [])

    if not quiz_results and not completed_tasks:
        st.info("No progress yet. Take a quiz or complete a study-plan task.")
        return

    st.markdown("### Quiz scores")
    if quiz_results:
        st.table(
            [
                {
                    "Topic": row.get("topic", "?"),
                    "Score": f"{row.get('score', 0)} / {row.get('total', 0)}",
                    "When": row.get("timestamp", ""),
                }
                for row in quiz_results
            ]
        )
    else:
        st.caption("No quiz scores yet.")

    st.markdown("### Completed study tasks")
    if completed_tasks:
        st.table(
            [
                {
                    "Plan": row.get("plan_id", "?"),
                    "Task": row.get("task_id", "?"),
                    "When": row.get("completed_at", ""),
                }
                for row in completed_tasks
            ]
        )
    else:
        st.caption("No completed tasks yet.")