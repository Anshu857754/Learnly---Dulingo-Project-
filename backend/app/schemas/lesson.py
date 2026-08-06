from typing import Literal

from pydantic import BaseModel, Field


class MCQPayload(BaseModel):
    """Full internal payload for an MCQ question -- includes the answer key.
    Never returned to the client as-is; see `to_public` in lesson_service."""

    question: str
    choices: list[str] = Field(min_length=4, max_length=4)
    correct_index: int = Field(ge=0, le=3)
    explanation_seed: str = ""


class FreeTextPayload(BaseModel):
    """Full internal payload for a free-text question -- includes the grading
    rubric. Never returned to the client as-is."""

    question: str
    rubric: str
    sample_answer: str = ""


class LessonGenerateRequest(BaseModel):
    question_type: Literal["mcq", "free_text", "auto"] = "auto"
    difficulty: int | None = Field(default=None, ge=1, le=5)
    language: Literal["en", "hinglish"] = "en"
    exclude_lesson_ids: list[int] = Field(
        default_factory=list,
        description=(
            "Lessons the learner has already seen in the current session. The cache is keyed by "
            "(concept, difficulty, question_type), all of which stay constant across a 5-question "
            "lesson, so without this the same cached row comes back twice and the learner sees a "
            "question they just answered."
        ),
    )


class LessonPublic(BaseModel):
    lesson_id: int
    concept_id: int
    question_type: str
    difficulty_level: int
    question: str
    choices: list[str] | None = None
