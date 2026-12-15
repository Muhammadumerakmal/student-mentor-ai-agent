"""Study planner panel: generate a plan and track completed tasks."""

import streamlit as st

from src import llm, progress
from src.tools.planner import PlanGenerationError, generate_plan
from src.validation import validate_user_input


def render() -> None:
    st.subheader("Study Planner")

    goal = st.text_input("Study goal", placeholder="e.g. Prepare for algebra test")
    days = st.number_input(
        "Days available", min_value=1, max_value=30, value=7, step=1
    )

    if st.button("Create plan"):
        is_valid, cleaned = validate_user_input(goal)
        if not is_valid:
            st.warning(cleaned)
        else:
            _generate_plan(cleaned, int(days))

    plan = st.session_state.get("study_plan")
    if plan is None:
        st.caption("Create a plan to see it here.")
        return

    st.markdown(f"**Goal:** {plan.goal}")
    for day in sorted({task.day for task in plan.tasks}):
        st.markdown(f"**Day {day}**")
        for task in [t for t in plan.tasks if t.day == day]:
            checked = st.checkbox(
                task.title,
                key=f"plan-{plan.plan_id}-{task.task_id}",
            )
            if checked:
                try:
                    progress.mark_task_complete(
                        plan.plan_id, task.task_id, title=task.title
                    )
                except OSError:
                    st.warning("Could not save this task right now.")


def _generate_plan(goal: str, days: int) -> None:
    """Ask the AI for a study plan and store it in session state."""
    try:
        with st.spinner("Building your study plan..."):
            plan = generate_plan(
                goal,
                f"{days} day(s)",
                st.session_state.get("language", "English"),
            )
    except llm.MissingAPIKeyError as error:
        st.error(str(error))
        return
    except PlanGenerationError as error:
        st.error(str(error))
        return
    except Exception as error:
        st.error(llm.friendly_error_message(error))
        return

    st.session_state["study_plan"] = plan