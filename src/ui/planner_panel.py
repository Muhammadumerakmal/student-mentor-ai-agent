"""Study planner panel: generate a plan and track completed tasks."""

import re

import streamlit as st

from src import guardrails, llm, progress
from src.tools.planner import PlanGenerationError, generate_plan
from src.validation import validate_user_input


def render() -> None:
    st.subheader("Make a study plan")
    st.caption(
        "Tell us what you want to learn and how much time you have. "
        "For explanations or advice, ask your mentor."
    )

    goal = st.text_input("What are you studying?", placeholder="e.g. Get ready for my algebra test")
    days = st.number_input(
        "How many days do you have?", min_value=1, max_value=30, value=7, step=1
    )

    if st.button("Make my plan"):
        is_valid, cleaned = validate_user_input(goal)
        if not is_valid:
            st.warning(cleaned)
        elif guardrails.is_internal_instruction_request(cleaned):
            st.info(guardrails.refusal(st.session_state.get("language", "English")))
        elif guardrails.is_tool_inventory_request(cleaned):
            st.info(guardrails.tool_inventory_reply(st.session_state.get("language", "English")))
        elif _looks_like_mentor_question(cleaned):
            st.info(
                "This page makes study plans. For an explanation or advice, "
                "please ask your mentor."
            )
        else:
            _generate_plan(cleaned, int(days))

    plan = st.session_state.get("study_plan")
    if plan is None:
        st.caption("Tell us what you are studying, then select **Make my plan**.")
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


def _looks_like_mentor_question(text: str) -> bool:
    """Route advice questions away while allowing direct plan requests."""
    cleaned = text.strip()
    asks_for_guidance = re.search(
        r"\b(explain|what is|what are|why|how do|how can|how should|"
        r"advice|help me understand|teach me|tell me about)\b",
        cleaned,
        re.IGNORECASE,
    )
    if asks_for_guidance:
        return True

    directly_requests_plan = re.search(
        r"\b(?:make|create|build|prepare|give|generate)\s+(?:me\s+)?"
        r"(?:a\s+)?(?:study\s+|revision\s+)?(?:plan|schedule)\b|"
        r"\b(?:plan|schedule)\s+(?:my|for my)\s+(?:study|revision|week|day)\b|"
        r"\b(?:i need|i want)\s+(?:a\s+)?(?:study\s+|revision\s+)?"
        r"(?:plan|schedule)\b",
        cleaned,
        re.IGNORECASE,
    )
    if directly_requests_plan:
        return False

    return bool(re.search(r"[?\uFF1F]", cleaned)) or len(cleaned) > 100


def _generate_plan(goal: str, days: int) -> None:
    """Ask the AI for a study plan and store it in session state."""
    st.session_state.pop("study_plan", None)
    try:
        preview = st.empty()
        preview.caption("Your study steps will show up here as they are made.")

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

        with st.spinner("Building your study plan..."):
            plan = generate_plan(
                goal,
                f"{days} day(s)",
                st.session_state.get("language", "English"),
                on_update=show_partial_plan,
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
