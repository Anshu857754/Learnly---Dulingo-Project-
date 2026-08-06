from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db import get_db
from app.models import User
from app.schemas.skill_tree import ConceptRef, NextActivityResponse
from app.services import srs

router = APIRouter(prefix="/api", tags=["next"])


@router.get("/next", response_model=NextActivityResponse)
def get_next(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> NextActivityResponse:
    activity = srs.get_next_activity(db, current_user.id)
    db.commit()

    concept_ref = None
    if activity.concept is not None:
        concept_ref = ConceptRef(id=activity.concept.id, slug=activity.concept.slug, title=activity.concept.title)

    return NextActivityResponse(
        mode=activity.mode,
        concept=concept_ref,
        suggested_difficulty=activity.suggested_difficulty,
        reason=activity.reason,
        next_review_at=activity.next_review_at,
    )
