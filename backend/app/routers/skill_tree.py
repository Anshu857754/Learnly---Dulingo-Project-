from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db import get_db
from app.models import Concept, Unit, User
from app.schemas.skill_tree import ConceptDetail, ConceptNode, SkillTreeResponse, UnitNode
from app.services import srs

router = APIRouter(prefix="/api", tags=["skill-tree"])


@router.get("/skill-tree", response_model=SkillTreeResponse)
def get_skill_tree(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> SkillTreeResponse:
    srs.sync_unlocks(db, current_user.id)
    db.commit()

    units = db.scalars(select(Unit).order_by(Unit.sort_order.asc())).all()
    unit_nodes: list[UnitNode] = []

    for unit in units:
        concepts = db.scalars(
            select(Concept).where(Concept.unit_id == unit.id).order_by(Concept.sort_order.asc())
        ).all()
        concept_nodes = []
        for concept in concepts:
            mastery = srs.get_or_create_mastery(db, current_user.id, concept.id)
            concept_nodes.append(
                ConceptNode(
                    id=concept.id,
                    slug=concept.slug,
                    title=concept.title,
                    status=mastery.status,
                    mastery_score=mastery.mastery_score,
                    difficulty_level=srs.difficulty_for_mastery(mastery.mastery_score),
                )
            )
        unit_nodes.append(
            UnitNode(id=unit.id, slug=unit.slug, title=unit.title, sort_order=unit.sort_order, concepts=concept_nodes)
        )

    db.commit()
    return SkillTreeResponse(units=unit_nodes)


@router.get("/concepts/{concept_id}", response_model=ConceptDetail)
def get_concept(concept_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ConceptDetail:
    concept = db.get(Concept, concept_id)
    if concept is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Concept not found")
    return ConceptDetail(id=concept.id, slug=concept.slug, title=concept.title, summary=concept.summary, unit_id=concept.unit_id)
