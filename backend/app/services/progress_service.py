"""Read and update self-reported skill progress."""

from datetime import datetime, timezone

from app.repositories.roadmap_repository import (
    RoadmapRepository,
    RoadmapRepositoryError,
)
from app.schemas.progress import ProgressResponse, ProgressUpdateRequest
from app.services.roadmap_service import RoadmapNotFoundError


class ProgressSkillNotFoundError(LookupError):
    """Raised when a skill is not part of the selected roadmap."""


def get_progress(
    roadmap_id: str,
    repository: RoadmapRepository,
    owner_user_id: str,
) -> ProgressResponse:
    if repository.get_roadmap(roadmap_id, owner_user_id) is None:
        raise RoadmapNotFoundError(f"Roadmap not found: {roadmap_id}")
    progress = repository.get_progress(roadmap_id, owner_user_id)
    if progress is None:
        raise RoadmapRepositoryError("The roadmap progress record is unavailable.")
    return ProgressResponse.model_validate(progress)


def update_progress(
    roadmap_id: str,
    request: ProgressUpdateRequest,
    repository: RoadmapRepository,
    owner_user_id: str,
) -> ProgressResponse:
    if repository.get_roadmap(roadmap_id, owner_user_id) is None:
        raise RoadmapNotFoundError(f"Roadmap not found: {roadmap_id}")
    progress = repository.get_progress(roadmap_id, owner_user_id)
    if progress is None:
        raise RoadmapRepositoryError("The roadmap progress record is unavailable.")
    if not any(
        entry["skill_name"] == request.skill_name
        for entry in progress["skills"]
    ):
        raise ProgressSkillNotFoundError(
            f"Skill is not part of this roadmap: {request.skill_name}"
        )

    updated_at = datetime.now(timezone.utc)
    completion_source = "self_reported" if request.status == "completed" else None
    milestone_completion_source = (
        "self_reported" if request.milestone_completed else None
    )
    updated = repository.update_skill_progress(
        roadmap_id=roadmap_id,
        owner_user_id=owner_user_id,
        skill_name=request.skill_name,
        status=request.status,
        milestone_completed=request.milestone_completed,
        completion_source=completion_source,
        milestone_completion_source=milestone_completion_source,
        updated_at=updated_at,
    )
    if updated is None:
        raise ProgressSkillNotFoundError(
            f"Skill is not part of this roadmap: {request.skill_name}"
        )
    return ProgressResponse.model_validate(updated)
