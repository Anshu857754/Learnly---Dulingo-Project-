"""Unit tests for the deterministic SRS/mastery engine. Deliberately has no
DB or LLM dependency -- update_mastery/quality_from_answer are pure functions
over a plain UserConceptMastery instance, so these run instantly and are the
first thing to point to in an interview as "here's the part that's not just
an LLM prompt."""

import uuid
from datetime import datetime, timezone

from app.models.mastery import MasteryStatus, UserConceptMastery
from app.services.srs import difficulty_for_mastery, quality_from_answer, update_mastery


def make_mastery(**overrides) -> UserConceptMastery:
    defaults = dict(
        user_id=uuid.uuid4(),
        concept_id=1,
        repetitions=0,
        ease_factor=2.5,
        interval_days=0,
        mastery_score=0.0,
        status=MasteryStatus.AVAILABLE,
        correct_streak=0,
        total_attempts=0,
        correct_attempts=0,
    )
    defaults.update(overrides)
    return UserConceptMastery(**defaults)


def test_quality_from_answer_mcq():
    assert quality_from_answer(is_correct=True, score=None) == 5
    assert quality_from_answer(is_correct=False, score=None) == 2


def test_quality_from_answer_free_text_score():
    assert quality_from_answer(is_correct=None, score=1.0) == 5
    assert quality_from_answer(is_correct=None, score=0.0) == 0
    assert quality_from_answer(is_correct=None, score=0.6) == 3


def test_first_correct_review_sets_interval_one_day():
    mastery = make_mastery()
    update_mastery(mastery, quality=5, now=datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert mastery.repetitions == 1
    assert mastery.interval_days == 1
    assert mastery.correct_streak == 1
    assert mastery.total_attempts == 1


def test_second_correct_review_sets_interval_six_days():
    mastery = make_mastery(repetitions=1, interval_days=1)
    update_mastery(mastery, quality=5, now=datetime(2026, 1, 2, tzinfo=timezone.utc))
    assert mastery.repetitions == 2
    assert mastery.interval_days == 6


def test_third_correct_review_multiplies_by_ease_factor():
    mastery = make_mastery(repetitions=2, interval_days=6, ease_factor=2.5)
    update_mastery(mastery, quality=5, now=datetime(2026, 1, 3, tzinfo=timezone.utc))
    assert mastery.repetitions == 3
    assert mastery.interval_days == round(6 * 2.5)


def test_incorrect_answer_resets_repetitions_and_interval():
    mastery = make_mastery(repetitions=3, interval_days=15, correct_streak=3)
    update_mastery(mastery, quality=2, now=datetime(2026, 1, 4, tzinfo=timezone.utc))
    assert mastery.repetitions == 0
    assert mastery.interval_days == 1
    assert mastery.correct_streak == 0


def test_mastery_score_is_clamped_between_zero_and_one():
    mastery = make_mastery(mastery_score=0.95)
    for _ in range(10):
        update_mastery(mastery, quality=5)
    assert 0.0 <= mastery.mastery_score <= 1.0

    mastery_low = make_mastery(mastery_score=0.05)
    for _ in range(10):
        update_mastery(mastery_low, quality=0)
    assert 0.0 <= mastery_low.mastery_score <= 1.0


def test_status_progresses_to_mastered_after_sustained_success():
    mastery = make_mastery(status=MasteryStatus.AVAILABLE)
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    for _ in range(6):
        update_mastery(mastery, quality=5, now=now)
    assert mastery.status == MasteryStatus.MASTERED


def test_locked_status_never_changes_via_update_mastery():
    mastery = make_mastery(status=MasteryStatus.LOCKED)
    update_mastery(mastery, quality=5)
    assert mastery.status == MasteryStatus.LOCKED


def test_difficulty_for_mastery_scales_with_score():
    assert difficulty_for_mastery(0.0) == 1
    assert difficulty_for_mastery(1.0) == 5
    assert 1 <= difficulty_for_mastery(0.5) <= 5
