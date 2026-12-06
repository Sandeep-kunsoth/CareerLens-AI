from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

from app.api.routes.career import router as career_router
from app.api.routes.jobs import router as jobs_router
from app.api.routes.ml import router as ml_router
from app.api.routes.resume_analysis import router as resume_analysis_router
from app.api.router import router
from app.config import get_settings
from app.database.indexes import ensure_database_indexes
from app.database.mongodb import (
    MongoDatabaseUnavailable,
    is_atlas_url,
    open_database,
    verify_database,
)
from app.repositories.workspace_repository import WorkspaceRepositoryError
from app.services.auth_service import validate_auth_settings

logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    del app
    validate_auth_settings(settings)
    if settings.mongodb_storage_mode == "memory":
        logger.warning(
            "CareerLens storage is explicitly using process-local memory."
        )
    elif not settings.mongodb_url:
        raise RuntimeError(
            "MONGODB_URL is required when MONGODB_STORAGE_MODE=mongo."
        )
    elif not is_atlas_url(settings.mongodb_url):
        raise RuntimeError("MONGODB_URL must use a MongoDB Atlas hostname.")
    else:
        try:
            with open_database(settings) as database:
                verify_database(database)
                ensure_database_indexes(database)
        except MongoDatabaseUnavailable as exc:
            raise RuntimeError(f"MongoDB startup verification failed. {exc}") from None
        except PyMongoError as exc:
            raise RuntimeError(f"MongoDB index setup failed ({type(exc).__name__}).") from None
    yield

app = FastAPI(
    title="CareerLens AI API",
    version="0.1.0",
    description="CareerLens AI authentication and career workspace API.",
    lifespan=lifespan,
)

cors_origins = []
for origin in settings.cors_origins.split(","):
    origin = origin.strip().rstrip("/")
    if origin:
        if not origin.startswith(("http://", "https://")):
            origin = f"https://{origin}"
        cors_origins.append(origin)
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(WorkspaceRepositoryError)
async def workspace_unavailable(
    _request: Request, _exc: WorkspaceRepositoryError,
) -> JSONResponse:
    return JSONResponse(
        status_code=503, content={"detail": "Career workspace is temporarily unavailable."},
    )

app.include_router(router, prefix="/api/v1")
app.include_router(career_router, prefix="/api")
app.include_router(jobs_router, prefix="/api")
app.include_router(ml_router, prefix="/api/ml")
app.include_router(resume_analysis_router, prefix="/api/resumes")
