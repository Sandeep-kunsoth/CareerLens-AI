from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_current_user
from app.database.collections import Collection
from app.repositories.workspace_repository import WorkspaceRepository, get_workspace_repository
from app.schemas.job import JobMatchRequest
from app.schemas.match import SavedJobMatch, SavedMatchRequest
from app.schemas.resume import ResumeAnalysisResponse
from app.services.job_service import JobCatalogUnavailable
from app.services.matching_service import match_jobs

router = APIRouter(prefix="/matches", tags=["matches"])


@router.post("", response_model=SavedJobMatch, status_code=201, summary="Rank jobs for a saved resume and save the results")
def create_match(
    request: SavedMatchRequest,
    current_user: dict = Depends(get_current_user),
    repository: WorkspaceRepository = Depends(get_workspace_repository),
) -> SavedJobMatch:
    owner = current_user["user_id"]
    resumes = repository.find(Collection.RESUMES, owner, {"id": request.resume_id})
    if not resumes:
        raise HTTPException(status_code=404, detail="Resume analysis not found.")
    try:
        results = match_jobs(JobMatchRequest(
            resume_analysis=ResumeAnalysisResponse.model_validate(resumes[0]),
            top_k=request.top_k,
        ))
    except JobCatalogUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    saved = SavedJobMatch(
        **results.model_dump(), id=str(uuid4()), resume_id=request.resume_id,
        created_at=datetime.now(timezone.utc),
    )
    repository.save(Collection.MATCHES, owner, saved.model_dump())
    return saved


@router.get("/{match_id}", response_model=SavedJobMatch, summary="Get saved matching results")
def get_match(
    match_id: str,
    current_user: dict = Depends(get_current_user),
    repository: WorkspaceRepository = Depends(get_workspace_repository),
) -> SavedJobMatch:
    records = repository.find(Collection.MATCHES, current_user["user_id"], {"id": match_id})
    if not records:
        raise HTTPException(status_code=404, detail="Matching results not found.")
    return SavedJobMatch.model_validate(records[0])
