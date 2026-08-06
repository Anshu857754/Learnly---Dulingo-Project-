from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db import get_db
from app.models import Concept, User
from app.models.mastery import MasteryStatus, UserConceptMastery
from app.schemas.skill_tree import ProfileResponse

router = APIRouter(prefix="/api", tags=["profile"])


@router.get("/profile", response_model=ProfileResponse)
def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ProfileResponse:
    concepts_total = db.scalar(select(func.count()).select_from(Concept)) or 0
    concepts_mastered = (
        db.scalar(
            select(func.count())
            .select_from(UserConceptMastery)
            .where(UserConceptMastery.user_id == current_user.id, UserConceptMastery.status == MasteryStatus.MASTERED)
        )
        or 0
    )

    return ProfileResponse(
        display_name=current_user.display_name,
        total_xp=current_user.total_xp,
        current_streak=current_user.current_streak,
        longest_streak=current_user.longest_streak,
        concepts_mastered=concepts_mastered,
        concepts_total=concepts_total,
        joined_at=current_user.created_at,
    )
