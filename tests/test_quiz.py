"""Quiz generation (mocked LLM) and deterministic scoring. Offline only."""

import pytest

from src.models import Quiz, QuizQuestion
from src.tools.quiz import (
    QuizGenerationError,
    build_quiz_messages,
    generate_quiz,
    score_quiz,
)


def _sample_quiz():
    return Quiz(
        topic="Math",
        questions=[
            QuizQuestion(question="1+1", options=["1", "2"], correct_index=1),
            QuizQuestion(question="2+2", options=["4", "5"], correct_index=0),
        ],
    )


class FakeStructured:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = 0

    def invoke(self, messages):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return self.result


class FakeModel:
    def __init__(self, structured):
        self.structured = structured

    def with_structured_output(self, schema):
        assert schema is Quiz
        return self.structured


def test_generate_quiz_returns_valid_quiz():
    structured = FakeStructured(result=_sample_quiz())
    quiz = generate_quiz("Math", "English", model=FakeModel(structured))
    assert quiz.topic == "Math"
    assert len(quiz.questions) == 2
    assert structured.calls == 1


def test_generate_quiz_retries_once_then_raises():
    structured = FakeStructured(error=ValueError("bad output"))
    with pytest.raises(QuizGenerationError):
        generate_quiz("Math", "English", model=FakeModel(structured))
    assert structured.calls == 2


def test_generate_quiz_rejects_prompt_disclosure_in_model_output():
    leaked = Quiz(
        topic="Math",
        questions=[
            QuizQuestion(
                question="The rules I follow are just guidelines.",
                options=["A", "B", "C", "D"],
                correct_index=0,
            )
        ],
    )
    with pytest.raises(QuizGenerationError, match="cannot share internal"):
        generate_quiz("Math", model=FakeModel(FakeStructured(result=leaked)))


def test_generate_quiz_does_not_send_tool_inventory_request_to_model():
    structured = FakeStructured(result=_sample_quiz())
    with pytest.raises(QuizGenerationError, match="explain topics"):
        generate_quiz("What tools do you have?", model=FakeModel(structured))
    assert structured.calls == 0


def test_quiz_prompt_contains_language_and_topic():
    messages = build_quiz_messages("Fractions", "Roman Urdu")
    system = messages[0][1]
    human = messages[1][1]
    assert "Roman Urdu" in system
    assert "Fractions" not in system
    assert "Fractions" in human


def test_scoring_all_correct():
    assert score_quiz(_sample_quiz(), {0: 1, 1: 0}) == (2, 2)


def test_scoring_all_wrong():
    assert score_quiz(_sample_quiz(), {0: 0, 1: 1}) == (0, 2)


def test_scoring_missing_answers_count_as_wrong():
    assert score_quiz(_sample_quiz(), {0: 1}) == (1, 2)
