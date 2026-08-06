"""Regression tests for question repetition within a single lesson.

A learner reported reaching question 5 of a 5-question lesson and being shown
question 4 again. Two independent paths could produce that, and both are
covered here: the DB-backed question cache handing back a row the learner had
just seen, and the LLM-outage fallback picking its phrasing at random.
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.models  # noqa: F401 - registers the models on Base.metadata
from app.db import Base
from app.models.concept import Concept
from app.models.lesson import Lesson, QuestionType
from app.models.unit import Unit
from app.services import lesson_service


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()


@pytest.fixture
def concept(db):
    unit = Unit(slug="foundations", title="Foundations", description="", sort_order=1)
    db.add(unit)
    db.flush()

    concept = Concept(
        slug="ml-what-is-ml",
        title="What is Machine Learning",
        summary="Learning patterns from data instead of hand-writing rules.",
        difficulty_base=1,
        unit_id=unit.id,
        sort_order=1,
    )
    db.add(concept)
    db.flush()
    return concept


def _cached_lesson(db, concept, prompt_hash, question="cached question") -> Lesson:
    lesson = Lesson(
        concept_id=concept.id,
        difficulty_level=2,
        question_type=QuestionType.MCQ,
        question_payload={"question": question, "choices": ["a", "b", "c", "d"], "correct_index": 0},
        model_used="some-real-model",
        prompt_hash=prompt_hash,
        usage_count=1,
    )
    db.add(lesson)
    db.flush()
    return lesson


def test_cached_lesson_is_reused_when_not_already_seen(db, concept):
    prompt_hash = lesson_service._prompt_hash(concept.id, 2, QuestionType.MCQ, "en")
    cached = _cached_lesson(db, concept, prompt_hash)

    result = lesson_service.generate_lesson_question(db, concept, 2, QuestionType.MCQ, language="en")

    assert result.id == cached.id
    assert result.usage_count == 2


def test_already_seen_lesson_is_not_served_again(db, concept):
    """The bug: cache key is (concept, difficulty, question_type), all of which
    are constant across a lesson, so the same row came back a second time."""
    prompt_hash = lesson_service._prompt_hash(concept.id, 2, QuestionType.MCQ, "en")
    seen = _cached_lesson(db, concept, prompt_hash, question="already answered")
    fresh = _cached_lesson(db, concept, prompt_hash, question="not yet seen")

    result = lesson_service.generate_lesson_question(
        db, concept, 2, QuestionType.MCQ, language="en", exclude_lesson_ids=[seen.id]
    )

    assert result.id == fresh.id


def test_excluding_every_cached_row_generates_instead_of_repeating(db, concept, monkeypatch):
    monkeypatch.setattr(
        lesson_service,
        "chat_completion_structured",
        lambda *a, **k: (_ for _ in ()).throw(lesson_service.LLMAllModelsFailedError()),
    )
    prompt_hash = lesson_service._prompt_hash(concept.id, 2, QuestionType.MCQ, "en")
    seen = _cached_lesson(db, concept, prompt_hash)

    result = lesson_service.generate_lesson_question(
        db, concept, 2, QuestionType.MCQ, language="en", exclude_lesson_ids=[seen.id]
    )

    assert result.id != seen.id


def test_prompt_hash_separates_languages(concept):
    en = lesson_service._prompt_hash(1, 2, QuestionType.MCQ, "en")
    hinglish = lesson_service._prompt_hash(1, 2, QuestionType.MCQ, "hinglish")
    assert en != hinglish


@pytest.mark.parametrize("language", ["en", "hinglish"])
@pytest.mark.parametrize("question_type", [QuestionType.MCQ, QuestionType.FREE_TEXT])
def test_fallback_phrasing_never_repeats_within_a_lesson(concept, language, question_type):
    """Random phrasing could serve the same wording twice in one 5-question
    lesson; rotating on the question index makes that impossible."""
    questions = [
        lesson_service._fallback_payload(concept, question_type, language, variant_index=i)["question"]
        for i in range(5)
    ]
    assert len(set(questions)) == 5


def test_fallback_uses_the_requested_language(concept):
    hinglish = lesson_service._fallback_payload(concept, QuestionType.MCQ, "hinglish", variant_index=0)
    assert "kaunsa" in hinglish["question"].lower()
