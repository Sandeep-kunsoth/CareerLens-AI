"""Load the labeled synthetic job catalog."""

import json
from functools import lru_cache
from pathlib import Path

from pydantic import ValidationError

from app.schemas.job import JobPosting

SAMPLE_JOBS_PATH = (
    Path(__file__).resolve().parents[3] / "datasets" / "sample_jobs.json"
)


class JobCatalogUnavailable(RuntimeError):
    """Raised when the synthetic job catalog cannot be loaded or validated."""


@lru_cache(maxsize=1)
def _load_job_catalog() -> tuple[JobPosting, ...]:
    if not SAMPLE_JOBS_PATH.is_file():
        raise JobCatalogUnavailable(f"Job catalog not found: {SAMPLE_JOBS_PATH}")
    try:
        raw_jobs = json.loads(SAMPLE_JOBS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise JobCatalogUnavailable("Unable to read the sample job catalog.") from exc

    if not isinstance(raw_jobs, list):
        raise JobCatalogUnavailable("The sample job catalog must be a JSON array.")
    try:
        jobs = tuple(JobPosting.model_validate(job) for job in raw_jobs)
    except ValidationError as exc:
        raise JobCatalogUnavailable("The sample job catalog is invalid.") from exc

    job_ids = [job.job_id for job in jobs]
    if len(job_ids) != len(set(job_ids)):
        raise JobCatalogUnavailable("The sample job catalog contains duplicate IDs.")
    if not jobs or any(not job.is_synthetic for job in jobs):
        raise JobCatalogUnavailable(
            "The sample job catalog must contain only synthetic demo jobs."
        )
    return jobs


def list_jobs() -> list[JobPosting]:
    return list(_load_job_catalog())
