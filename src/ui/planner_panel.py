"""Study planner panel: generate a plan and track completed tasks."""

import re

import streamlit as st

from src import guardrails, llm, progress
from src.tools.planner import PlanGenerationError, generate_plan
from src.validation import validate_user_input


def render() -> None:
    st.subheader("Study Planner")
    st.caption(
        "Use this tab to turn a study goal into a schedule. "
        "For an explanation, a misconception, or advice, ask your Mentor instead."
    )

    goal = st.text_input("Study goal", placeholder="e.g. Prepare for algebra test")
    days = st.number_input(
        "Days available", min_value=1, max_value=30, value=7, step=1
    )

    if st.button("Create plan"):
        is_valid, cleaned = validate_user_input(goal)
        if not is_valid:
            st.warning(cleaned)
        elif guardrails.is_internal_instruction_request(cleaned):
            st.info(guardrails.refusal(st.session_state.get("language", "English")))
        elif _looks_like_mentor_question(cleaned):
            st.info(
                "This tab creates study plans from goals. For an explanation or "
                "advice, please ask your question in the Mentor tab."
            )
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
