from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_current_user
from app.repositories.roadmap_repository import (
    RoadmapRepository,
    RoadmapRepositoryError,
    get_roadmap_repository,
)
from app.schemas.roadmap import (
    RoadmapGenerationRequest,
    RoadmapResponse,
    RoadmapStatusResponse,
)
from app.services.job_service import JobCatalogUnavailable
from app.services.roadmap_service import (
    JobNotFoundError,
    RoadmapNotFoundError,
    generate_roadmap,
    get_roadmap,
    get_roadmap_status,
)

router = APIRouter(prefix="/roadmaps", tags=["roadmaps"])


@router.post(
    "",
    response_model=RoadmapResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate and save a personalized career roadmap",
)
def create_roadmap(
    request: RoadmapGenerationRequest,
    current_user: dict = Depends(get_current_user),
    repository: RoadmapRepository = Depends(get_roadmap_repository),
) -> RoadmapResponse:
    try:
        return generate_roadmap(
            request,
            repository,
            owner_user_id=str(current_user["user_id"]),
        )
    except JobNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except (JobCatalogUnavailable, RoadmapRepositoryError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.get(
    "/{roadmap_id}",
    response_model=RoadmapResponse,
    summary="Retrieve a saved career roadmap",
)
def read_roadmap(
    roadmap_id: str,
    current_user: dict = Depends(get_current_user),
    repository: RoadmapRepository = Depends(get_roadmap_repository),
) -> RoadmapResponse:
    try:
        return get_roadmap(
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


@router.get(
    "/{roadmap_id}/status",
    response_model=RoadmapStatusResponse,
    summary="View roadmap completion status",
)
def read_roadmap_status(
    roadmap_id: str,
    current_user: dict = Depends(get_current_user),
    repository: RoadmapRepository = Depends(get_roadmap_repository),
) -> RoadmapStatusResponse:
    try:
        return get_roadmap_status(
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
