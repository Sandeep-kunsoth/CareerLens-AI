from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_current_user
from app.repositories.roadmap_repository import (
    RoadmapRepository,
    RoadmapRepositoryError,
    get_roadmap_repository,
)
from app.schemas.progress import ProgressResponse, ProgressUpdateRequest
from app.services.progress_service import (
    ProgressSkillNotFoundError,
    get_progress,
    update_progress,
)
from app.services.roadmap_service import RoadmapNotFoundError

router = APIRouter(prefix="/progress", tags=["skill progress"])


@router.get(
    "/{roadmap_id}",
    response_model=ProgressResponse,
    summary="Retrieve skill progress for a roadmap",
)
def read_progress(
    roadmap_id: str,
    current_user: dict = Depends(get_current_user),
    repository: RoadmapRepository = Depends(get_roadmap_repository),
) -> ProgressResponse:
    try:
        return get_progress(
            roadmap_id,
            repository,
            owner_user_id=str(current_user["user_id"]),
        )
    except RoadmapNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except RoadmapRepositoryError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.patch(
    "/{roadmap_id}",
    response_model=ProgressResponse,
    summary="Update a skill's self-reported progress",
)
def change_progress(
    roadmap_id: str,
    request: ProgressUpdateRequest,
    current_user: dict = Depends(get_current_user),
    repository: RoadmapRepository = Depends(get_roadmap_repository),
) -> ProgressResponse:
    try:
        return update_progress(
            roadmap_id,
            request,
            repository,
            owner_user_id=str(current_user["user_id"]),
        )
    except (RoadmapNotFoundError, ProgressSkillNotFoundError) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except RoadmapRepositoryError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
