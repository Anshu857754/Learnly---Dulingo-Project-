"""XP awarding and daily-streak bookkeeping.

Kept separate from srs.py deliberately: SRS/mastery is about "what does the
user know", XP/streaks are about "keep the user coming back". They update
together on every attempt but are conceptually different systems, and this
split keeps each one easy to unit-test and reason about on its own.
"""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models.user import User
from app.models.xp import XpLedger

BASE_XP_MCQ_CORRECT = 10
BASE_XP_FREE_TEXT = 15  # free-text is harder to answer well, worth more
DIFFICULTY_XP_BONUS_PER_LEVEL = 2


def xp_for_attempt(question_type: str, difficulty_level: int, quality: int) -> int:
    """quality is the same 0-5 SM-2 quality score used by srs.py, so XP scales
    with how well the user actually did, not just pass/fail."""
    if quality < 3:
        return 0

    base = BASE_XP_FREE_TEXT if question_type == "free_text" else BASE_XP_MCQ_CORRECT
    bonus = (difficulty_level - 1) * DIFFICULTY_XP_BONUS_PER_LEVEL
    quality_multiplier = quality / 5
    return round((base + bonus) * quality_multiplier)


def award_xp(db: Session, user: User, delta: int, reason: str, attempt_id: int | None = None) -> None:
    if delta <= 0:
        return
    user.total_xp += delta
    db.add(XpLedger(user_id=user.id, delta=delta, reason=reason, attempt_id=attempt_id))


def update_streak(user: User, today: date | None = None) -> bool:
    """Advance the user's daily streak if this is their first activity today.
    Returns True if the streak count changed (i.e. this was a new day)."""
    today = today or date.today()

    if user.last_active_date == today:
        return False  # already counted today

    if user.last_active_date == today - timedelta(days=1):
        user.current_streak += 1
    else:
        user.current_streak = 1  # missed a day (or first-ever activity) -- restart

    user.longest_streak = max(user.longest_streak, user.current_streak)
    user.last_active_date = today
    return True
