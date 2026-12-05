from typing import Literal

from fastapi import APIRouter

from app.api.routes import (
    auth,
    resumes,
    jobs,
    matches,
    skills,
    progress,
    roadmaps,
    assistant,
    dashboard,
)

router = APIRouter()


@router.get("/health", tags=["system"])
def health() -> dict[str, Literal["ok"]]:
    return {"status": "ok"}


router.include_router(auth.router)
router.include_router(resumes.router)
router.include_router(jobs.router)
router.include_router(matches.router)
router.include_router(skills.router)
router.include_router(progress.router)
router.include_router(roadmaps.router)
router.include_router(assistant.router)
router.include_router(dashboard.router)
