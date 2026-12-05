from fastapi import APIRouter, HTTPException, status
from starlette.concurrency import run_in_threadpool

from app.schemas.job import JobMatchRequest, JobMatchResponse, JobPosting
from app.services.job_service import JobCatalogUnavailable, list_jobs as load_jobs
from app.services.matching_service import match_jobs as match_jobs_service

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=list[JobPosting], summary="List synthetic demo jobs")
def list_jobs() -> list[JobPosting]:
    try:
        return load_jobs()
    except JobCatalogUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.post(
    "/match",
    response_model=JobMatchResponse,
    summary="Rank jobs against a structured resume analysis",
    description=(
        "Compatibility scores combine explicit skill coverage and, when resume "
        "text is supplied and the local embedding model is available, semantic "
        "similarity. Scores are not probabilities of getting hired."
    ),
)
async def match_jobs(
    request: JobMatchRequest,
) -> JobMatchResponse:
    try:
        return await run_in_threadpool(match_jobs_service, request)
    except JobCatalogUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
