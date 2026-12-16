"""Pydantic models used for structured AI output and saved data.

Pydantic validates the data Gemini returns before the app uses it, so a
malformed response becomes a clear error instead of a crash.
"""

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class GuardrailVerdict(BaseModel):
    """Structured semantic review result from the configured Gemini model."""

    verdict: Literal["ALLOW", "BLOCK", "REVIEW"]
    rationale: str = Field(min_length=1, max_length=500)


class QuizQuestion(BaseModel):
    """One multiple-choice question."""

    question: str = Field(min_length=1)
    options: list[str] = Field(min_length=4, max_length=4)
    correct_index: int = Field(ge=0)

    @model_validator(mode="after")
    def _index_must_point_to_an_option(self):
        if self.correct_index >= len(self.options):
            raise ValueError("correct_index must point to an existing option")
        return self


class Quiz(BaseModel):
    """A generated quiz: a topic plus at least one question."""

    topic: str = Field(min_length=1)
    questions: list[QuizQuestion] = Field(min_length=1)


class StudyTask(BaseModel):
    """One task in a study plan, with a stable id."""

    task_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    day: int = Field(ge=1)


class StudyPlan(BaseModel):
    """A study plan made of day-by-day tasks."""

    plan_id: str = Field(min_length=1)
    goal: str = Field(min_length=1)
    tasks: list[StudyTask] = Field(min_length=1)


# --- Draft models (what the LLM is asked to produce) ------------------------
# The model should not invent ids; we add stable ids ourselves. These draft
# models keep the LLM output simple and predictable.


class PlannedTaskDraft(BaseModel):
    title: str = Field(min_length=1)
    day: int = Field(ge=1)


class StudyPlanDraft(BaseModel):
    goal: str = Field(min_length=1)
    tasks: list[PlannedTaskDraft] = Field(min_length=1)
