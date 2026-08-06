from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db import get_db
from app.models import Attempt, Concept, Lesson, User
from app.models.lesson import QuestionType
from app.schemas.attempt import AttemptRequest, AttemptResponse, MasteryOut
from app.services import grading_service, rag_service, srs, xp_service

router = APIRouter(prefix="/api", tags=["attempts"])

WRONG_ANSWER_SCORE_THRESHOLD = 0.6


def _mastery_snapshot(mastery) -> dict:
    return {
        "mastery_score": mastery.mastery_score,
        "status": mastery.status,
        "repetitions": mastery.repetitions,
        "ease_factor": mastery.ease_factor,
    }


@router.post("/attempts", response_model=AttemptResponse)
def submit_attempt(
    payload: AttemptRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AttemptResponse:
    lesson = db.get(Lesson, payload.lesson_id)
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found")

    concept = db.get(Concept, lesson.concept_id)
    if concept is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Concept not found")

    is_correct: bool | None = None
    score: float | None = None
    ai_feedback: str | None = None
    correct_index: int | None = None

    if lesson.question_type == QuestionType.MCQ:
        is_correct, score = grading_service.grade_mcq(lesson, payload.answer)
        correct_index = lesson.question_payload["correct_index"]
    else:
        grading_result, _model_used = grading_service.grade_free_text(lesson, payload.answer, payload.language)
        score = grading_result.score
        ai_feedback = grading_result.feedback

    is_wrong = (lesson.question_type == QuestionType.MCQ and not is_correct) or (
        lesson.question_type == QuestionType.FREE_TEXT and (score or 0) < WRONG_ANSWER_SCORE_THRESHOLD
    )

    mastery = srs.get_or_create_mastery(db, current_user.id, concept.id)
    mastery_before = _mastery_snapshot(mastery)

    quality = srs.quality_from_answer(is_correct=is_correct, score=score if lesson.question_type == QuestionType.FREE_TEXT else None)
    srs.update_mastery(mastery, quality)

    xp_awarded = xp_service.xp_for_attempt(lesson.question_type, lesson.difficulty_level, quality)

    attempt = Attempt(
        user_id=current_user.id,
        lesson_id=lesson.id,
        concept_id=concept.id,
        user_answer=payload.answer,
        is_correct=is_correct,
        score=score,
        ai_feedback=ai_feedback,
        xp_awarded=xp_awarded,
        mastery_before=mastery_before,
        mastery_after=_mastery_snapshot(mastery),
    )
    db.add(attempt)
    db.flush()

    xp_service.award_xp(db, current_user, xp_awarded, reason=f"attempt:{concept.slug}", attempt_id=attempt.id)
    xp_service.update_streak(current_user)

    explanation = None
    if is_wrong:
        question_text = lesson.question_payload.get("question", "")
        explanation = rag_service.explain_why(db, concept, question_text, payload.answer, payload.language)

    db.commit()
    db.refresh(mastery)
    db.refresh(current_user)

    return AttemptResponse(
        attempt_id=attempt.id,
        is_correct=is_correct,
        score=score,
        ai_feedback=ai_feedback,
        correct_index=correct_index,
        xp_awarded=xp_awarded,
        new_streak=current_user.current_streak,
        mastery=MasteryOut(
            mastery_score=mastery.mastery_score,
            status=mastery.status,
            next_review_at=mastery.next_review_at,
            repetitions=mastery.repetitions,
            ease_factor=mastery.ease_factor,
        ),
        explanation=explanation,
    )
