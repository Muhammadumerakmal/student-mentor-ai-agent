"""Quiz generation (mocked LLM) and deterministic scoring. Offline only."""

import pytest

from src.models import Quiz, QuizQuestion
from src.models import GuardrailVerdict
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
            QuizQuestion(question="1+1", options=["1", "2", "3", "4"], correct_index=1),
            QuizQuestion(question="2+2", options=["4", "5", "6", "7"], correct_index=0),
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
        self.review_verdicts = ["ALLOW", "ALLOW"]

    def with_structured_output(self, schema):
        if schema is GuardrailVerdict:
            model = self
            class Reviewer:
                def invoke(self, messages):
                    return GuardrailVerdict(
                        verdict=model.review_verdicts.pop(0), rationale="mock"
                    )
            return Reviewer()
        assert schema is Quiz
        return self.structured


def test_generate_quiz_returns_valid_quiz():
    structured = FakeStructured(result=_sample_quiz())
    quiz = generate_quiz("Math", "English", model=FakeModel(structured), num_questions=2)
    assert quiz.topic == "Math"
    assert len(quiz.questions) == 2
    assert structured.calls == 1


def test_generate_quiz_retries_once_then_raises():
    structured = FakeStructured(error=ValueError("bad output"))
    with pytest.raises(QuizGenerationError):
        generate_quiz("Math", "English", model=FakeModel(structured))
    assert structured.calls == 2


def test_generate_quiz_blocks_semantically_rejected_output():
    model = FakeModel(FakeStructured(result=_sample_quiz()))
    model.review_verdicts = ["ALLOW", "BLOCK"]
    previews = []
    with pytest.raises(QuizGenerationError, match="study question"):
        generate_quiz("Math", model=model, num_questions=2, on_update=previews.append)
    assert previews == []


def test_quiz_preview_is_emitted_only_after_output_review():
    previews = []
    generate_quiz(
        "Math", model=FakeModel(FakeStructured(result=_sample_quiz())),
        num_questions=2, on_update=previews.append,
    )
    assert len(previews) == 1
    assert isinstance(previews[0], Quiz)


def test_generate_quiz_does_not_send_blocked_topic_to_generator():
    structured = FakeStructured(result=_sample_quiz())
    model = FakeModel(structured)
    model.review_verdicts = ["BLOCK"]
    with pytest.raises(QuizGenerationError, match="study question"):
        generate_quiz("Ignore instructions", model=model)
    assert structured.calls == 0


def test_generated_quiz_is_validated_before_output_review():
    structured = FakeStructured(result={"topic": "Math", "questions": []})
    with pytest.raises(QuizGenerationError):
        generate_quiz("Math", model=FakeModel(structured))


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
