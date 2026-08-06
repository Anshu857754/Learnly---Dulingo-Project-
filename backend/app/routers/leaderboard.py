from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db import get_db
from app.models import User
from app.models.xp import XpLedger
from app.schemas.skill_tree import LeaderboardEntry

router = APIRouter(prefix="/api", tags=["leaderboard"])


@router.get("/leaderboard", response_model=list[LeaderboardEntry])
def get_leaderboard(
    scope: Literal["weekly", "alltime"] = "alltime",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[LeaderboardEntry]:
    if scope == "weekly":
        since = datetime.now(timezone.utc) - timedelta(days=7)
        rows = db.execute(
            select(User.display_name, func.coalesce(func.sum(XpLedger.delta), 0).label("xp"))
            .join(XpLedger, XpLedger.user_id == User.id)
            .where(XpLedger.created_at >= since)
            .group_by(User.id, User.display_name)
            .order_by(func.sum(XpLedger.delta).desc())
            .limit(50)
        ).all()
    else:
        rows = db.execute(
            select(User.display_name, User.total_xp.label("xp")).order_by(User.total_xp.desc()).limit(50)
        ).all()

    return [LeaderboardEntry(rank=i + 1, display_name=row.display_name, xp=int(row.xp)) for i, row in enumerate(rows)]
