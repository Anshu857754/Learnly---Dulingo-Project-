from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.schemas.rag import RagExplanation


class AttemptRequest(BaseModel):
    lesson_id: int
    answer: str
    # Language for feedback/explanations we write back. It does NOT constrain
    # what the learner may write -- answers in Hinglish or Hindi are always
    # accepted and graded on understanding alone.
    language: Literal["en", "hinglish"] = "en"


class MasteryOut(BaseModel):
    mastery_score: float
    status: str
    next_review_at: datetime | None
    repetitions: int
    ease_factor: float


class AttemptResponse(BaseModel):
    attempt_id: int
    is_correct: bool | None = None
    score: float | None = None
    ai_feedback: str | None = None
    correct_index: int | None = None  # MCQ only; safe to reveal now that the lesson has been answered
    xp_awarded: int
    new_streak: int
    mastery: MasteryOut
    explanation: RagExplanation | None = None
