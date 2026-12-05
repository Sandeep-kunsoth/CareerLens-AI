from fastapi import APIRouter, HTTPException, status

from app.schemas.simulation import SimulationRequest, SimulationResponse
from app.services.simulator_service import (
    JobNotFoundError,
    simulate_career,
)
from app.services.job_service import JobCatalogUnavailable

router = APIRouter(prefix="/career", tags=["career"])


@router.post(
    "/simulate",
    response_model=SimulationResponse,
    summary="Simulate hypothetical skills against a job",
    description=(
        "Compares skill coverage before and after hypothetical additions. "
        "The endpoint does not verify proficiency or recalculate semantic similarity."
    ),
)
def simulate(request: SimulationRequest) -> SimulationResponse:
    try:
        return simulate_career(request)
    except JobNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except JobCatalogUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
