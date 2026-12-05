from datetime import datetime, timezone
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from starlette.concurrency import run_in_threadpool

from app.api.dependencies import get_current_user
from app.api.routes.resume_analysis import (
    analyze_ats_uploaded_resume,
    analyze_uploaded_resume,
)
from app.config import Settings, get_settings
from app.database.collections import Collection
from app.repositories.workspace_repository import (
    WorkspaceRepository,
    WorkspaceRepositoryError,
    get_workspace_repository,
)
from app.schemas.ats import ATSCheckResponse
from app.schemas.resume import ResumeSummary, SavedResumeAnalysis

router = APIRouter(prefix="/resumes", tags=["resumes"])
MAX_SAVED_MENTIONS_PER_SKILL = 20


@router.post(
    "/ats-check",
    response_model=ATSCheckResponse,
    summary="Check heuristic ATS readiness of a PDF resume",
)
async def ats_check_resume(
    file: Annotated[UploadFile, File(description="PDF resume, up to 5 MB")],
    settings: Settings = Depends(get_settings),
) -> ATSCheckResponse:
    return await analyze_ats_uploaded_resume(file, settings)


@router.get("", response_model=list[ResumeSummary], summary="List saved resume analyses")
def list_resumes(
    current_user: dict = Depends(get_current_user),
    repository: WorkspaceRepository = Depends(get_workspace_repository),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[ResumeSummary]:
    records = repository.find(
        Collection.RESUMES, current_user["user_id"], {},
        limit=limit, offset=offset, fields=tuple(ResumeSummary.model_fields),
    )
    return [ResumeSummary.model_validate(record) for record in records]


@router.post("", response_model=SavedResumeAnalysis, status_code=201, summary="Analyze and save a PDF resume")
async def upload_resume(
    file: Annotated[UploadFile, File(description="PDF resume, up to 5 MB")],
    current_user: dict = Depends(get_current_user),
    repository: WorkspaceRepository = Depends(get_workspace_repository),
) -> SavedResumeAnalysis:
    analysis = await analyze_uploaded_resume(file)
    if any(len(skill.evidence) > MAX_SAVED_MENTIONS_PER_SKILL for skill in analysis.detected_skills):
        analysis.warnings.append("Saved analyses keep up to 20 evidence mentions per skill.")
        for skill in analysis.detected_skills:
            skill.evidence = skill.evidence[:MAX_SAVED_MENTIONS_PER_SKILL]
    saved = SavedResumeAnalysis(
        **analysis.model_dump(), id=str(uuid4()), created_at=datetime.now(timezone.utc),
    )
    await run_in_threadpool(
        repository.save, Collection.RESUMES, current_user["user_id"], saved.model_dump(),
    )
    return saved


@router.get("/{resume_id}", response_model=SavedResumeAnalysis, summary="Get a saved resume analysis")
def get_resume(
    resume_id: str,
    current_user: dict = Depends(get_current_user),
    repository: WorkspaceRepository = Depends(get_workspace_repository),
) -> SavedResumeAnalysis:
    records = repository.find(Collection.RESUMES, current_user["user_id"], {"id": resume_id})
    if not records:
        raise HTTPException(status_code=404, detail="Resume analysis not found.")
    return SavedResumeAnalysis.model_validate(records[0])


@router.delete(
    "/{resume_id}",
    status_code=204,
    response_class=Response,
    summary="Delete only an owned resume analysis history record",
)
def delete_resume(
    resume_id: str,
    current_user: dict = Depends(get_current_user),
    repository: WorkspaceRepository = Depends(get_workspace_repository),
) -> Response:
    try:
        deleted = repository.delete(
            Collection.RESUMES,
            current_user["user_id"],
            resume_id,
        )
    except WorkspaceRepositoryError as exc:
        raise HTTPException(
            status_code=503,
            detail="Resume history is temporarily unavailable.",
        ) from exc
    if not deleted:
        raise HTTPException(status_code=404, detail="Resume analysis not found.")
    return Response(status_code=204)
