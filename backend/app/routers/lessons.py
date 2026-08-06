from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db import get_db
from app.models import Concept, User
from app.models.mastery import MasteryStatus
from app.schemas.lesson import LessonGenerateRequest, LessonPublic
from app.services import lesson_service, srs

router = APIRouter(prefix="/api", tags=["lessons"])


@router.post("/lessons/{concept_id}/generate", response_model=LessonPublic)
def generate_lesson(
    concept_id: int,
    payload: LessonGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LessonPublic:
    concept = db.get(Concept, concept_id)
    if concept is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Concept not found")

    srs.sync_unlocks(db, current_user.id)
    mastery = srs.get_or_create_mastery(db, current_user.id, concept.id)
    if mastery.status == MasteryStatus.LOCKED:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Concept is locked -- complete its prerequisites first")

    difficulty = payload.difficulty or (
        srs.difficulty_for_mastery(mastery.mastery_score) if mastery.total_attempts > 0 else concept.difficulty_base
    )

    lesson = lesson_service.generate_lesson_question(
        db,
        concept,
        difficulty,
        payload.question_type,
        language=payload.language,
        exclude_lesson_ids=payload.exclude_lesson_ids,
    )
    db.commit()
    return lesson_service.to_public(lesson)
