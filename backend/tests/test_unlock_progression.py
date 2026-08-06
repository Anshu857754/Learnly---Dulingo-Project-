"""Progression tests: finishing a lesson well must open the next concept.

A learner completed a 5-question lesson at 60% and was stuck. Unlocking used to
require the previous concept to be MASTERED, which takes about six straight
perfect answers and drives the review interval past 21 days -- so the concept
they had just finished wasn't due again for weeks, the next one stayed LOCKED,
and `/api/next` had nothing to hand back at all.
"""

import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.models  # noqa: F401 - registers models on Base.metadata
from app.db import Base
from app.models.attempt import Attempt
from app.models.concept import Concept, ConceptPrerequisite
from app.models.lesson import Lesson, QuestionType
from app.models.mastery import MasteryStatus
from app.models.unit import Unit
from app.models.user import User
from app.services import srs

LESSON_SCORES_AT_60_PCT = [1.0, 0.9, 0.2, 0.8, 0.1]  # mean 0.6 -- what the app calls "3 out of 5"


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()


@pytest.fixture
def world(db):
    """Two concepts in a chain: second requires the first."""
    unit = Unit(slug="foundations", title="Foundations", description="", sort_order=1)
    db.add(unit)
    db.flush()

    first = Concept(slug="ml-what-is-ml", title="What Is ML", summary="s", difficulty_base=1, unit_id=unit.id, sort_order=1)
    second = Concept(slug="ml-supervised", title="Supervised vs Unsupervised", summary="s", difficulty_base=1, unit_id=unit.id, sort_order=2)
    db.add_all([first, second])
    db.flush()
    db.add(ConceptPrerequisite(concept_id=second.id, prerequisite_concept_id=first.id))

    user = User(id=uuid.uuid4(), email="a@b.c", password_hash="x", display_name="Learner")
    db.add(user)
    db.flush()

    srs.sync_unlocks(db, user.id)
    return user, first, second


def _play_lesson(db, user, concept, scores):
    """Answer a full lesson, writing the same rows the attempts endpoint would."""
    lesson = Lesson(
        concept_id=concept.id,
        difficulty_level=1,
        question_type=QuestionType.FREE_TEXT,
        question_payload={"question": "q", "rubric": "r"},
        model_used="m",
        prompt_hash=f"h{concept.id}",
        usage_count=1,
    )
    db.add(lesson)
    db.flush()

    mastery = srs.get_or_create_mastery(db, user.id, concept.id)
    for score in scores:
        db.add(
            Attempt(
                user_id=user.id,
                lesson_id=lesson.id,
                concept_id=concept.id,
                user_answer="a",
                score=score,
                xp_awarded=1,
                mastery_before={},
                mastery_after={},
            )
        )
        srs.update_mastery(mastery, srs.quality_from_answer(is_correct=None, score=score))
    db.flush()


def test_sixty_percent_lesson_unlocks_the_next_concept(db, world):
    user, first, second = world
    assert srs.get_or_create_mastery(db, user.id, second.id).status == MasteryStatus.LOCKED

    _play_lesson(db, user, first, LESSON_SCORES_AT_60_PCT)
    srs.sync_unlocks(db, user.id)

    assert srs.get_or_create_mastery(db, user.id, second.id).status == MasteryStatus.AVAILABLE


def test_next_activity_returns_the_new_concept_after_a_passing_lesson(db, world):
    """The user-visible symptom: "Move to next" had nothing to move to."""
    user, first, second = world
    _play_lesson(db, user, first, LESSON_SCORES_AT_60_PCT)

    activity = srs.get_next_activity(db, user.id)

    assert activity.concept is not None, "no next activity -- this is the reported dead end"
    assert activity.concept.id == second.id
    assert activity.mode == "new"


def test_failing_lesson_keeps_the_next_concept_locked(db, world):
    user, first, second = world

    _play_lesson(db, user, first, [0.2, 0.0, 0.4, 0.1, 0.3])  # mean 0.2
    srs.sync_unlocks(db, user.id)

    assert srs.get_or_create_mastery(db, user.id, second.id).status == MasteryStatus.LOCKED


def test_unlock_boundary_is_strictly_above_forty_percent(db, world):
    user, first, second = world

    _play_lesson(db, user, first, [0.4, 0.4, 0.4, 0.4, 0.4])  # exactly 0.40, not "more than"
    srs.sync_unlocks(db, user.id)
    assert srs.get_or_create_mastery(db, user.id, second.id).status == MasteryStatus.LOCKED

    _play_lesson(db, user, first, [0.5, 0.4, 0.4, 0.4, 0.4])  # 0.44
    srs.sync_unlocks(db, user.id)
    assert srs.get_or_create_mastery(db, user.id, second.id).status == MasteryStatus.AVAILABLE


def test_only_the_most_recent_lesson_counts(db, world):
    """A learner who bombed first and improved should still progress."""
    user, first, second = world

    _play_lesson(db, user, first, [0.0, 0.0, 0.0, 0.0, 0.0])
    _play_lesson(db, user, first, [0.9, 0.9, 0.9, 0.9, 0.9])
    srs.sync_unlocks(db, user.id)

    assert srs.get_or_create_mastery(db, user.id, second.id).status == MasteryStatus.AVAILABLE


def test_untouched_concept_does_not_unlock_anything(db, world):
    user, _first, second = world
    assert srs.recent_average_score(db, user.id, second.id) is None
    assert srs.get_or_create_mastery(db, user.id, second.id).status == MasteryStatus.LOCKED
