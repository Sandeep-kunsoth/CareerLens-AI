from fastapi import APIRouter, HTTPException

from app.resume_processing.skill_normalizer import list_canonical_skills
from app.schemas.skill import Skill

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("", response_model=list[Skill], summary="List canonical skills")
def list_skills() -> list[Skill]:
    try:
        return [Skill(id=name, name=name) for name in list_canonical_skills()]
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=503, detail="The skill taxonomy is temporarily unavailable.") from exc
