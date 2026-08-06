from datetime import datetime

from pydantic import BaseModel


class ConceptNode(BaseModel):
    id: int
    slug: str
    title: str
    status: str
    mastery_score: float
    difficulty_level: int


class UnitNode(BaseModel):
    id: int
    slug: str
    title: str
    sort_order: int
    concepts: list[ConceptNode]


class SkillTreeResponse(BaseModel):
    units: list[UnitNode]


class ConceptRef(BaseModel):
    id: int
    slug: str
    title: str


class NextActivityResponse(BaseModel):
    mode: str
    concept: ConceptRef | None = None
    suggested_difficulty: int
    reason: str
    next_review_at: datetime | None = None


class ConceptDetail(BaseModel):
    id: int
    slug: str
    title: str
    summary: str
    unit_id: int


class ProfileResponse(BaseModel):
    display_name: str
    total_xp: int
    current_streak: int
    longest_streak: int
    concepts_mastered: int
    concepts_total: int
    joined_at: datetime


class LeaderboardEntry(BaseModel):
    rank: int
    display_name: str
    xp: int
