# API documentation

The local FastAPI server exposes interactive documentation at
`http://127.0.0.1:8000/docs` and OpenAPI JSON at
`http://127.0.0.1:8000/openapi.json`.

`GET /api/v1/health` responds with `{"status":"ok"}` after startup.

The Angular workspace sends a bearer token to these routes.

| Route | Result |
| --- | --- |
| `GET /api/v1/dashboard` | Latest resume analysis, latest matches for that resume, latest roadmap, and its completion summary |
| `GET /api/v1/resumes?offset=0&limit=20` | Resume history for the signed-in account, newest first |
| `POST /api/v1/resumes` | Analyze the multipart `file` and save the derived result |
| `GET /api/v1/resumes/{resume_id}` | Retrieve a saved analysis |
| `POST /api/v1/matches` | Rank demo jobs using a saved `resume_id` and optional `top_k` |
| `GET /api/v1/matches/{match_id}` | Retrieve saved scores and skill evidence |
| `GET /api/v1/auth/me` | Retrieve the signed-in account profile |

Missing dashboard records are returned as `null`. A record owned by another account returns the same HTTP 404 as an unknown record.

The canonical simulation route is `POST /api/career/simulate`. The versioned skills catalog, `GET /api/v1/skills`, comes from the existing taxonomy. The stateless `POST /api/resumes/analyze` and `POST /api/jobs/match` retain their existing request and response formats.
