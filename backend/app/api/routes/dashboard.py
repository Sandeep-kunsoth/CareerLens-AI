from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_current_user
from app.repositories.roadmap_repository import (
    RoadmapRepository, RoadmapRepositoryError, get_roadmap_repository,
)
from app.repositories.workspace_repository import WorkspaceRepository, get_workspace_repository
from app.services.dashboard_service import DashboardSummary, get_dashboard_summary

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardSummary, summary="Get the signed-in user's dashboard")
def get_dashboard(
    current_user: dict = Depends(get_current_user),
    workspace: WorkspaceRepository = Depends(get_workspace_repository),
    roadmaps: RoadmapRepository = Depends(get_roadmap_repository),
) -> DashboardSummary:
    try:
        return get_dashboard_summary(current_user["user_id"], workspace, roadmaps)
    except RoadmapRepositoryError as exc:
        raise HTTPException(status_code=503, detail="Saved roadmaps are temporarily unavailable.") from exc
