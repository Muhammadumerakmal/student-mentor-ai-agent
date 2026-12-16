"""Pydantic model validation tests (quiz and plan). Offline only."""

import pytest
from pydantic import ValidationError

from src.models import (
    PlannedTaskDraft,
    Quiz,
    QuizQuestion,
    StudyPlan,
    StudyPlanDraft,
    StudyTask,
)


def test_valid_quiz_question():
    question = QuizQuestion(
        question="2 + 2?", options=["2", "3", "4", "5"], correct_index=2
    )
    assert question.correct_index == 2


def test_quiz_requires_four_answer_options():
    with pytest.raises(ValidationError):
        QuizQuestion(question="?", options=["a", "b", "c"], correct_index=0)


def test_correct_index_out_of_range_rejected():
    with pytest.raises(ValidationError):
        QuizQuestion(question="?", options=["a", "b"], correct_index=2)


def test_question_requires_exactly_four_options():
    with pytest.raises(ValidationError):
        QuizQuestion(question="?", options=["a", "b", "c"], correct_index=0)


def test_quiz_requires_at_least_one_question():
    with pytest.raises(ValidationError):
        Quiz(topic="Math", questions=[])


def test_quiz_requires_topic():
    with pytest.raises(ValidationError):
        Quiz(topic="", questions=[QuizQuestion(question="?", options=["a", "b"], correct_index=0)])


def test_valid_study_plan():
    plan = StudyPlan(
        plan_id="p1",
        goal="Revise algebra",
        tasks=[StudyTask(task_id="t1", title="Read chapter 1", day=1)],
    )
    assert len(plan.tasks) == 1


def test_plan_requires_tasks():
    with pytest.raises(ValidationError):
        StudyPlan(plan_id="p1", goal="g", tasks=[])


def test_task_day_must_be_positive():
    with pytest.raises(ValidationError):
        StudyTask(task_id="t1", title="read", day=0)


def test_valid_plan_draft():
    draft = StudyPlanDraft(
        goal="Revise",
        tasks=[PlannedTaskDraft(title="Read", day=1)],
    )
    assert draft.tasks[0].day == 1
