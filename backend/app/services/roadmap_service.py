"""Generate and retrieve deterministic, job-specific career roadmaps."""

from datetime import datetime, timezone
from uuid import uuid4

from app.ml.recommendation_engine import rank_jobs
from app.ml.requirement_matcher import normalize_resume_skills
from app.repositories.roadmap_repository import (
    RoadmapRepository,
    RoadmapRepositoryError,
)
from app.schemas.roadmap import (
    RoadmapGenerationRequest,
    RoadmapResponse,
    RoadmapSkillRecommendation,
    RoadmapStatusResponse,
)
from app.services.job_service import list_jobs


class JobNotFoundError(LookupError):
    """Raised when a requested target job is not in the job catalog."""


class RoadmapNotFoundError(LookupError):
    """Raised when a saved roadmap ID does not exist."""


def generate_roadmap(
    request: RoadmapGenerationRequest,
    repository: RoadmapRepository,
    owner_user_id: str,
) -> RoadmapResponse:
    job = next(
        (job for job in list_jobs() if job.job_id == request.target_job_id),
        None,
    )
    if job is None:
        raise JobNotFoundError(f"Unknown job ID: {request.target_job_id}")

    current_skills = normalize_resume_skills(request.current_resume_skills)
    match = rank_jobs([job], list(current_skills), None, top_k=1)[0]
    recommendations: list[RoadmapSkillRecommendation] = []
    ordered_missing = [
        *((skill, "required") for skill in match.missing_required_skills),
        *((skill, "preferred") for skill in match.missing_preferred_skills),
    ]

    for position, (skill, requirement_type) in enumerate(ordered_missing, start=1):
        is_required = requirement_type == "required"
        requirement_label = "required" if is_required else "preferred"
        recommendations.append(
            RoadmapSkillRecommendation(
                skill_name=skill,
                reason=(
                    f"{skill} is a {requirement_label} skill for "
                    f"{job.title} and is not in the supplied resume skills."
                ),
                requirement_type=requirement_type,
                priority="high" if is_required else "medium",
                priority_order=position,
                learning_activities=[
                    f"Practice {skill} in a small task related to {job.title}.",
                    f"Document an example of using {skill} and the result.",
                ],
                prerequisite_skills=[],
                suggested_milestone=(
                    f"Complete and document a small {job.title} task that uses "
                    f"{skill}."
                ),
                estimated_learning_duration=None,
            )
        )

    now = datetime.now(timezone.utc)
    roadmap = RoadmapResponse(
        roadmap_id=str(uuid4()),
        target_job_id=job.job_id,
        target_job_title=job.title,
        current_resume_skills=list(current_skills),
        current_match_score=match.overall_match_score,
        required_skill_coverage=match.required_skill_coverage,
        preferred_skill_coverage=match.preferred_skill_coverage,
        skills=recommendations,
        created_at=now,
    )
    progress = {
        "roadmap_id": roadmap.roadmap_id,
        "skills": [
            {
                "skill_name": item.skill_name,
                "status": "planned",
                "milestone_completed": False,
                "completion_source": None,
                "milestone_completion_source": None,
                "updated_at": now,
            }
            for item in recommendations
        ],
        "updated_at": now,
    }

    roadmap_record = roadmap.model_dump(mode="python")
    roadmap_record["owner_user_id"] = owner_user_id
    progress["owner_user_id"] = owner_user_id
    repository.create_roadmap(roadmap_record)
    repository.create_progress(progress)
    return roadmap


def get_roadmap(
    roadmap_id: str,
    repository: RoadmapRepository,
    owner_user_id: str,
) -> RoadmapResponse:
    record = repository.get_roadmap(roadmap_id, owner_user_id)
    if record is None:
        raise RoadmapNotFoundError(f"Roadmap not found: {roadmap_id}")
    return RoadmapResponse.model_validate(record)


def get_roadmap_status(
    roadmap_id: str,
    repository: RoadmapRepository,
    owner_user_id: str,
) -> RoadmapStatusResponse:
    if repository.get_roadmap(roadmap_id, owner_user_id) is None:
        raise RoadmapNotFoundError(f"Roadmap not found: {roadmap_id}")
    progress = repository.get_progress(roadmap_id, owner_user_id)
    if progress is None:
        raise RoadmapRepositoryError("The roadmap progress record is unavailable.")

    return summarize_roadmap_progress(progress)


def summarize_roadmap_progress(progress: dict) -> RoadmapStatusResponse:
    entries = progress["skills"]
    total_skills = len(entries)
    planned = sum(entry["status"] == "planned" for entry in entries)
    learning = sum(entry["status"] == "learning" for entry in entries)
    completed = sum(entry["status"] == "completed" for entry in entries)
    completed_milestones = sum(
        entry["milestone_completed"] for entry in entries
    )
    completion_percentage = (
        round(100.0 * completed / total_skills, 2) if total_skills else 0.0
    )

    return RoadmapStatusResponse(
        roadmap_id=progress["roadmap_id"],
        total_skills=total_skills,
        planned_skills=planned,
        learning_skills=learning,
        completed_skills=completed,
        completed_milestones=completed_milestones,
        total_milestones=total_skills,
        completion_percentage=completion_percentage,
        completion_is_self_reported=(
            completed > 0 or completed_milestones > 0
        ),
        updated_at=progress["updated_at"],
    )
