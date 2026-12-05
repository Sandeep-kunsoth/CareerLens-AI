from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, StringConstraints

from app.ml.model_loader import (
    ModelArtifactError,
    predict_category as classify_resume,
)

router = APIRouter(tags=["machine learning"])


class PredictCategoryRequest(BaseModel):
    resume_text: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1),
    ]


class PredictCategoryResponse(BaseModel):
    category: str


@router.post(
    "/predict-category",
    response_model=PredictCategoryResponse,
    summary="Predict a resume's job category",
)
def predict_category(request: PredictCategoryRequest) -> PredictCategoryResponse:
    try:
        category = classify_resume(request.resume_text)
    except (FileNotFoundError, ModelArtifactError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return PredictCategoryResponse(category=category)
