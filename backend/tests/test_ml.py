from pathlib import Path

import pytest
from httpx import AsyncClient

from app.api.routes import ml
from app.ml import model_loader

pytestmark = pytest.mark.anyio


async def test_predict_category_rejects_whitespace_resume(
    client: AsyncClient,
) -> None:
    response = await client.post(
        "/api/ml/predict-category",
        json={"resume_text": "   "},
    )

    assert response.status_code == 422


async def test_predict_category_reports_missing_model(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    model_loader._load_model.cache_clear()
    monkeypatch.setattr(model_loader, "MODEL_PATH", tmp_path / "missing.joblib")

    response = await client.post(
        "/api/ml/predict-category",
        json={"resume_text": "Python developer"},
    )

    assert response.status_code == 503
    assert "Trained model not found" in response.json()["detail"]
