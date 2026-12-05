"""Build the dashboard from the signed-in owner's saved workspace."""

from pydantic import BaseModel

from app.database.collections import Collection
from app.repositories.roadmap_repository import RoadmapRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.match import SavedJobMatch
from app.schemas.resume import SavedResumeAnalysis
from app.schemas.roadmap import RoadmapResponse, RoadmapStatusResponse
from app.services.roadmap_service import summarize_roadmap_progress


class DashboardSummary(BaseModel):
    resume_analysis: SavedResumeAnalysis | None
    job_matches: SavedJobMatch | None
    roadmap: RoadmapResponse | None
    roadmap_status: RoadmapStatusResponse | None


def get_dashboard_summary(
    owner: str, workspace: WorkspaceRepository, roadmaps: RoadmapRepository,
) -> DashboardSummary:
    resumes = workspace.find(Collection.RESUMES, owner, {})
    resume = SavedResumeAnalysis.model_validate(resumes[0]) if resumes else None
    matches = (
        workspace.find(Collection.MATCHES, owner, {"resume_id": resume.id})
        if resume else []
    )
    roadmap_record = roadmaps.latest_roadmap(owner)
    roadmap = RoadmapResponse.model_validate(roadmap_record) if roadmap_record else None
    progress = roadmaps.get_progress(roadmap.roadmap_id, owner) if roadmap else None
    return DashboardSummary(
        resume_analysis=resume,
        job_matches=SavedJobMatch.model_validate(matches[0]) if matches else None,
        roadmap=roadmap,
        roadmap_status=summarize_roadmap_progress(progress) if progress else None,
    )
