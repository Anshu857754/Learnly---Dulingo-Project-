"""Deterministic spaced-repetition / mastery engine (simplified SM-2).

This module intentionally contains zero LLM calls. The only thing an LLM ever
supplies into this pipeline is a single scalar "quality" measurement derived
from correctness (MCQ) or an AI-graded score (free-text) -- see
`quality_from_answer`. Everything downstream of that scalar (what happens to
ease_factor/interval/mastery_score/status, and what to serve next) is a plain,
auditable, unit-testable algorithm.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.attempt import Attempt
from app.models.concept import Concept, ConceptPrerequisite
from app.models.mastery import MasteryStatus, UserConceptMastery
from app.models.unit import Unit

LEARNING_MASTERY_THRESHOLD = 0.6
MASTERED_MASTERY_THRESHOLD = 0.85
MASTERED_MIN_REPETITIONS = 4
MASTERED_MIN_INTERVAL_DAYS = 21

# Progression gate. Reaching MASTERED takes ~6 straight perfect answers and
# pushes the review interval past 21 days, so gating unlocks on it stranded
# anyone who merely did *well*: their current concept wasn't due again for
# weeks and the next one stayed locked, leaving "practise the same thing again"
# as the only move. Passing a lesson is the gate instead; MASTERED still
# unlocks, it's just no longer the only way through.
UNLOCK_SCORE_THRESHOLD = 0.40
UNLOCK_LOOKBACK_ATTEMPTS = 5  # one lesson's worth, so a bad start doesn't haunt a learner who improved


def quality_from_answer(is_correct: bool | None, score: float | None) -> int:
    """Map an MCQ correctness flag or an AI-graded free-text score (0-1) to an
    SM-2 quality rating 0-5. This is the deliberate seam between "the LLM
    measures" and "the algorithm decides": the LLM never sees or influences
    ease_factor/interval/mastery_score directly.
    """
    if score is not None:
        return max(0, min(5, round(score * 5)))
    if is_correct:
        return 5
    return 2


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _recompute_status(mastery: UserConceptMastery) -> str:
    if mastery.status == MasteryStatus.LOCKED:
        return MasteryStatus.LOCKED
    if (
        mastery.mastery_score >= MASTERED_MASTERY_THRESHOLD
        and mastery.repetitions >= MASTERED_MIN_REPETITIONS
        and mastery.interval_days >= MASTERED_MIN_INTERVAL_DAYS
    ):
        return MasteryStatus.MASTERED
    if mastery.mastery_score >= LEARNING_MASTERY_THRESHOLD:
        return MasteryStatus.REVIEW
    if mastery.total_attempts > 0:
        return MasteryStatus.LEARNING
    return MasteryStatus.AVAILABLE


def update_mastery(mastery: UserConceptMastery, quality: int, now: datetime | None = None) -> UserConceptMastery:
    """Apply one SM-2 update in place and return the same object."""
    now = now or datetime.now(timezone.utc)

    mastery.total_attempts += 1
    if quality >= 3:
        mastery.correct_attempts += 1
        mastery.correct_streak += 1
    else:
        mastery.correct_streak = 0

    if quality < 3:
        mastery.repetitions = 0
        mastery.interval_days = 1
    else:
        if mastery.repetitions == 0:
            mastery.interval_days = 1
        elif mastery.repetitions == 1:
            mastery.interval_days = 6
        else:
            mastery.interval_days = round(mastery.interval_days * mastery.ease_factor)
        mastery.repetitions += 1

    mastery.ease_factor = max(
        1.3,
        mastery.ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)),
    )
    mastery.mastery_score = _clamp(0.7 * mastery.mastery_score + 0.3 * (quality / 5), 0.0, 1.0)

    mastery.last_reviewed_at = now
    mastery.next_review_at = now + timedelta(days=mastery.interval_days)
    mastery.status = _recompute_status(mastery)

    return mastery


def difficulty_for_mastery(mastery_score: float) -> int:
    return max(1, min(5, round(mastery_score * 5) + 1))


def get_or_create_mastery(db: Session, user_id: uuid.UUID, concept_id: int) -> UserConceptMastery:
    mastery = db.scalar(
        select(UserConceptMastery).where(
            UserConceptMastery.user_id == user_id, UserConceptMastery.concept_id == concept_id
        )
    )
    if mastery is None:
        mastery = UserConceptMastery(user_id=user_id, concept_id=concept_id, status=MasteryStatus.LOCKED)
        db.add(mastery)
        db.flush()
    return mastery


def recent_average_score(db: Session, user_id: uuid.UUID, concept_id: int) -> float | None:
    """Mean score over the learner's most recent attempts on a concept, or None
    if they've never attempted it. This is the same number the lesson-complete
    screen reports as accuracy, which is the point -- a learner told they scored
    60% should not then be judged against some other, invisible figure."""
    scores = (
        db.execute(
            select(Attempt.score)
            .where(
                Attempt.user_id == user_id,
                Attempt.concept_id == concept_id,
                Attempt.score.is_not(None),
            )
            .order_by(Attempt.id.desc())
            .limit(UNLOCK_LOOKBACK_ATTEMPTS)
        )
        .scalars()
        .all()
    )
    if not scores:
        return None
    return sum(scores) / len(scores)


def _concept_passed(db: Session, user_id: uuid.UUID, concept_id: int) -> bool:
    mastery = db.scalar(
        select(UserConceptMastery).where(
            UserConceptMastery.user_id == user_id, UserConceptMastery.concept_id == concept_id
        )
    )
    if mastery is not None and mastery.status == MasteryStatus.MASTERED:
        return True

    average = recent_average_score(db, user_id, concept_id)
    return average is not None and average > UNLOCK_SCORE_THRESHOLD


def _prerequisites_met(db: Session, user_id: uuid.UUID, concept_id: int) -> bool:
    prereq_ids = [
        row[0]
        for row in db.execute(
            select(ConceptPrerequisite.prerequisite_concept_id).where(
                ConceptPrerequisite.concept_id == concept_id
            )
        ).all()
    ]
    if not prereq_ids:
        return True

    # Prerequisite lists are one or two entries deep in this curriculum, so a
    # per-concept check costs less than it looks.
    return all(_concept_passed(db, user_id, prereq_id) for prereq_id in prereq_ids)


def sync_unlocks(db: Session, user_id: uuid.UUID) -> list[Concept]:
    """Ensure a UserConceptMastery row exists for every concept, and flip
    LOCKED -> AVAILABLE for any concept whose prerequisites are now all
    mastered. Returns concepts newly unlocked by this call (empty on a
    steady-state check). Cheap enough to call on every skill-tree fetch."""
    newly_unlocked: list[Concept] = []
    concepts = db.scalars(select(Concept)).all()

    for concept in concepts:
        mastery = get_or_create_mastery(db, user_id, concept.id)
        if mastery.status == MasteryStatus.LOCKED and _prerequisites_met(db, user_id, concept.id):
            mastery.status = MasteryStatus.AVAILABLE
            newly_unlocked.append(concept)

    db.flush()
    return newly_unlocked


@dataclass
class NextActivity:
    mode: str  # "review" | "new" | "caught_up"
    concept: Concept | None
    suggested_difficulty: int
    reason: str
    next_review_at: datetime | None = None


def get_next_activity(db: Session, user_id: uuid.UUID) -> NextActivity:
    sync_unlocks(db, user_id)
    now = datetime.now(timezone.utc)

    due = db.execute(
        select(UserConceptMastery, Concept)
        .join(Concept, Concept.id == UserConceptMastery.concept_id)
        .where(
            UserConceptMastery.user_id == user_id,
            UserConceptMastery.status.in_([MasteryStatus.LEARNING, MasteryStatus.REVIEW]),
            UserConceptMastery.next_review_at <= now,
        )
        .order_by(UserConceptMastery.next_review_at.asc())
        .limit(1)
    ).first()
    if due is not None:
        mastery, concept = due
        return NextActivity(
            mode="review",
            concept=concept,
            suggested_difficulty=difficulty_for_mastery(mastery.mastery_score),
            reason="due_review",
            next_review_at=mastery.next_review_at,
        )

    new_candidate = db.execute(
        select(UserConceptMastery, Concept)
        .join(Concept, Concept.id == UserConceptMastery.concept_id)
        .join(Unit, Unit.id == Concept.unit_id)
        .where(
            UserConceptMastery.user_id == user_id,
            UserConceptMastery.status == MasteryStatus.AVAILABLE,
        )
        .order_by(Unit.sort_order.asc(), Concept.sort_order.asc())
        .limit(1)
    ).first()
    if new_candidate is not None:
        _mastery, concept = new_candidate
        return NextActivity(
            mode="new",
            concept=concept,
            suggested_difficulty=concept.difficulty_base,
            reason="next_new",
        )

    upcoming = db.scalar(
        select(UserConceptMastery.next_review_at)
        .where(
            UserConceptMastery.user_id == user_id,
            UserConceptMastery.status.in_([MasteryStatus.LEARNING, MasteryStatus.REVIEW]),
        )
        .order_by(UserConceptMastery.next_review_at.asc())
        .limit(1)
    )
    return NextActivity(mode="caught_up", concept=None, suggested_difficulty=1, reason="caught_up", next_review_at=upcoming)
