"""Study planner panel: generate a plan and track completed tasks."""

import streamlit as st

from src import language, llm, progress
from src.tools.planner import PlanGenerationError, generate_plan
from src.validation import validate_user_input


def render() -> None:
    selected_language = st.session_state.get("language", "English")
    st.subheader(language.ui_text("plan_title", selected_language))
    st.caption(language.ui_text("plan_hint", selected_language))

    goal = st.text_input(language.ui_text("plan_goal", selected_language), placeholder="e.g. Get ready for my algebra test")
    days = st.number_input(
        language.ui_text("plan_days", selected_language), min_value=1, max_value=30, value=7, step=1
    )

    if st.button(language.ui_text("make_plan", selected_language)):
        is_valid, cleaned = validate_user_input(goal)
        if not is_valid:
            st.warning(cleaned)
        else:
            _generate_plan(cleaned, int(days))

    plan = st.session_state.get("study_plan")
    if plan is None:
        st.caption(language.ui_text("plan_ready", selected_language))
        return

    st.markdown(f"**{language.ui_text('plan_goal_label', selected_language)}:** {plan.goal}")
    for day in sorted({task.day for task in plan.tasks}):
        st.markdown(f"**{language.ui_text('day_label', selected_language).format(day=day)}**")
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
                    st.warning(language.ui_text("plan_save_failed", selected_language))


def _generate_plan(goal: str, days: int) -> None:
    """Ask the AI for a study plan and store it in session state."""
    st.session_state.pop("study_plan", None)
    try:
        preview = st.empty()
        selected_language = st.session_state.get("language", "English")
        preview.caption(language.ui_text("plan_ready", selected_language))

        def show_partial_plan(partial) -> None:
            tasks = (
                partial.get("tasks")
                if isinstance(partial, dict)
                else getattr(partial, "tasks", None)
            )
            if not tasks:
                return
            lines = []
            for task in tasks:
                if isinstance(task, dict):
                    day = task.get("day")
                    title = task.get("title")
                else:
                    day = task.day
                    title = task.title
                if isinstance(day, int) and isinstance(title, str) and title.strip():
                    lines.append(f"- **Day {day}:** {title}")
            if lines:
                preview.markdown("\n".join(lines))

        with st.spinner(language.ui_text("plan_wait", selected_language)):
            plan = generate_plan(
                goal,
                f"{days} day(s)",
                selected_language,
                on_update=show_partial_plan,
                max_days=days,
            )
    except llm.MissingAPIKeyError as error:
        preview.empty()
        st.error(str(error))
        return
    except PlanGenerationError as error:
        preview.empty()
        st.error(str(error))
        return
    except Exception as error:
        preview.empty()
        st.error(llm.friendly_error_message(error))
        return

    preview.empty()
    st.session_state["study_plan"] = plan
