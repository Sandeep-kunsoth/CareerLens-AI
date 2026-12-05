import pytest
from httpx import AsyncClient

from app.config import Settings, get_settings
from app.main import app
from app.repositories.roadmap_repository import InMemoryRoadmapRepository, get_roadmap_repository
from app.repositories.user_repository import InMemoryUserRepository, get_user_repository
from app.repositories.workspace_repository import InMemoryWorkspaceRepository, get_workspace_repository
from tests.pdf_helpers import create_pdf

pytestmark = pytest.mark.anyio


@pytest.fixture
def isolated_workspace():
    users = InMemoryUserRepository()
    roadmaps = InMemoryRoadmapRepository()
    workspace = InMemoryWorkspaceRepository()
    settings = Settings(_env_file=None, auth_jwt_secret="isolated-dashboard-test-secret-123456")
    overrides = {
        get_settings: lambda: settings,
        get_user_repository: lambda: users,
        get_roadmap_repository: lambda: roadmaps,
        get_workspace_repository: lambda: workspace,
    }
    app.dependency_overrides.update(overrides)
    yield
    for dependency in overrides:
        app.dependency_overrides.pop(dependency, None)


async def sign_in(client: AsyncClient, email: str) -> dict[str, str]:
    auth = {"email": email, "password": "WorkspaceTest!123"}
    registration = await client.post("/api/v1/auth/register", json={**auth, "full_name": "Test User"})
    assert registration.status_code == 201
    login = await client.post("/api/v1/auth/login", json=auth)
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


async def test_dashboard_uses_saved_results_and_keeps_accounts_isolated(
    client: AsyncClient, isolated_workspace,
) -> None:
    assert (await client.get("/api/v1/dashboard")).status_code == 401
    owner = await sign_in(client, "workspace-owner@example.com")
    other = await sign_in(client, "workspace-other@example.com")
    empty = {
        "resume_analysis": None, "job_matches": None, "roadmap": None, "roadmap_status": None,
    }
    assert (await client.get("/api/v1/dashboard", headers=owner)).json() == empty

    pdf = create_pdf(["Python developer. Built REST APIs with FastAPI and PostgreSQL."])
    file = {"file": ("test-resume.pdf", pdf, "application/pdf")}
    upload = await client.post("/api/v1/resumes", headers=owner, files=file)
    assert upload.status_code == 201
    resume = upload.json()
    assert "Python" in resume["normalized_skills"]
    assert "resume_text" not in resume
    resume_url = f"/api/v1/resumes/{resume['id']}"
    assert (await client.get(resume_url, headers=owner)).json() == resume
    assert (await client.get("/api/v1/resumes?limit=1", headers=owner)).json()[0]["id"] == resume["id"]

    requested_match = {"resume_id": resume["id"], "top_k": 3}
    match = await client.post("/api/v1/matches", headers=owner, json=requested_match)
    assert match.status_code == 201
    matches = match.json()
    assert 0 < len(matches["matches"]) <= 3
    match_url = f"/api/v1/matches/{matches['id']}"
    assert (await client.get(match_url, headers=owner)).json() == matches

    created = await client.post("/api/v1/roadmaps", headers=owner, json={
        "target_job_id": matches["matches"][0]["job"]["job_id"],
        "current_resume_skills": resume["normalized_skills"],
    })
    assert created.status_code == 201
    roadmap = created.json()
    progress_url = f"/api/v1/progress/{roadmap['roadmap_id']}"
    assert (await client.patch(progress_url, headers=owner, json={
        "skill_name": roadmap["skills"][0]["skill_name"],
        "status": "completed", "milestone_completed": True,
    })).status_code == 200

    summary = (await client.get("/api/v1/dashboard", headers=owner)).json()
    assert summary["resume_analysis"] == resume
    assert summary["job_matches"] == matches
    assert summary["roadmap"] == roadmap
    assert summary["roadmap_status"]["completed_skills"] == 1
    assert (await client.get("/api/v1/dashboard", headers=other)).json() == empty
    assert (await client.get("/api/v1/resumes", headers=other)).json() == []
    for url in (resume_url, match_url, progress_url):
        assert (await client.get(url, headers=other)).status_code == 404
    assert (await client.post("/api/v1/matches", headers=other, json=requested_match)).status_code == 404

    replacement = await client.post("/api/v1/resumes", headers=owner, files=file)
    assert replacement.status_code == 201
    summary = (await client.get("/api/v1/dashboard", headers=owner)).json()
    assert summary["resume_analysis"]["id"] == replacement.json()["id"]
    assert summary["job_matches"] is None


async def test_resume_delete_is_owner_scoped_and_uses_unique_record_ids(
    client: AsyncClient, isolated_workspace,
) -> None:
    assert (await client.delete("/api/v1/resumes/missing-id")).status_code == 401
    owner = await sign_in(client, "resume-delete-owner@example.com")
    other = await sign_in(client, "resume-delete-other@example.com")
    pdf = create_pdf(["Python developer. Built REST APIs with FastAPI and PostgreSQL."])
    file = {"file": ("duplicate-name.pdf", pdf, "application/pdf")}

    first_upload = await client.post("/api/v1/resumes", headers=owner, files=file)
    second_upload = await client.post("/api/v1/resumes", headers=owner, files=file)
    first_resume = first_upload.json()
    second_resume = second_upload.json()
    assert first_upload.status_code == second_upload.status_code == 201
    assert first_resume["original_filename"] == second_resume["original_filename"]
    assert first_resume["id"] != second_resume["id"]

    match_response = await client.post(
        "/api/v1/matches",
        headers=owner,
        json={"resume_id": first_resume["id"], "top_k": 3},
    )
    assert match_response.status_code == 201
    saved_match_url = f"/api/v1/matches/{match_response.json()['id']}"

    first_url = f"/api/v1/resumes/{first_resume['id']}"
    second_url = f"/api/v1/resumes/{second_resume['id']}"
    assert (await client.delete(first_url, headers=other)).status_code == 404
    assert (await client.get(first_url, headers=owner)).status_code == 200

    deleted = await client.delete(first_url, headers=owner)
    assert deleted.status_code == 204
    assert (await client.get(first_url, headers=owner)).status_code == 404
    assert (await client.get(saved_match_url, headers=owner)).status_code == 200
    listed = await client.get("/api/v1/resumes", headers=owner)
    assert [record["id"] for record in listed.json()] == [second_resume["id"]]
    assert (await client.delete(second_url, headers=other)).status_code == 404
    assert (await client.get(second_url, headers=owner)).status_code == 200
    assert (
        await client.delete("/api/v1/resumes/unknown-resume-id", headers=owner)
    ).status_code == 404
