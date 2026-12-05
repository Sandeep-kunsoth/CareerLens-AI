# CareerLens AI

CareerLens AI combines a FastAPI backend with an Angular career workspace for resume analysis, explainable job matching, skill simulations, and personalized roadmaps. Accounts use JWT authentication, and roadmap/progress data is scoped to the signed-in user. Demo job listings are synthetic and are not real vacancies.

## Run locally

Use Node.js 24 and Python 3.12. The backend uses MongoDB Atlas by default and checks the connection before accepting requests.

Configure `backend/.env` with the MongoDB Atlas settings, a private `AUTH_JWT_SECRET` (at least 32 characters), and `GROQ_API_KEY`. Set `AI_PROVIDER=groq`, `GROQ_MODEL` (defaults to `openai/gpt-oss-20b`), and `GROQ_TIMEOUT_SECONDS` as needed. Do not commit the file. The assistant endpoint returns a configuration error when the Groq key is absent; other API features remain available. Start FastAPI in a PowerShell terminal from the project root.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

On macOS or Linux, use `python3 -m venv .venv` and `.venv/bin/python -m ...`.

Start Angular in a second terminal from the project root. In Windows PowerShell, use `npm.cmd` if script execution is restricted. The development proxy forwards `/api/*` to FastAPI; the API origin is configurable in `frontend/src/environments/`.

```sh
cd frontend
npm ci
npm start
```

| View | Address |
| --- | --- |
| Angular app | http://localhost:4200 |
| FastAPI interactive docs | http://127.0.0.1:8000/docs |
| API health | http://127.0.0.1:8000/api/v1/health |

Register or sign in, then use the dashboard to analyze a PDF, match against demo jobs, simulate skill changes, build a roadmap, and track progress. Your dashboard reloads the latest saved analysis, its latest match results, and your latest roadmap and progress from the API.

The API saves resume analysis metadata and up to 20 detected mentions per skill. It discards the PDF and the full extracted text after processing.

For an Atlas connection error, verify the cluster's IP access list includes the backend host's egress address and that outbound TCP can reach the configured Atlas nodes. A connection can reach TCP and still fail the certificate-verified TLS handshake. See the [Atlas connection troubleshooting guide](https://www.mongodb.com/docs/atlas/troubleshoot-connection/).

## AI Career Assistant

The authenticated `POST /api/v1/assistant/chat` endpoint uses the official Groq Python SDK and the production-supported `openai/gpt-oss-20b` model by default. It sends the user's current question and, when a saved roadmap is selected, only that owner's target role, normalized resume-listed skills, roadmap gaps, and skill-progress states to Groq. It does not send raw resume text, names, email addresses, passwords, JWTs, database credentials, or external job descriptions. Resume-listed skills are treated as unverified, and completed progress is labeled self-reported.

The assistant uses stateless text generation; CareerLens does not persist chat messages. The Angular conversation exists only in page memory. Groq is an external provider, so its handling of requests is governed by the configured Groq plan and terms. The model is set with `GROQ_MODEL`; requests are bounded by `GROQ_TIMEOUT_SECONDS`. Invalid credentials, rate limits, unavailable models, network failures, and provider timeouts are reported as errors instead of returning fabricated answers.

For Render, set `AI_PROVIDER=groq`, `GROQ_API_KEY`, `GROQ_MODEL=openai/gpt-oss-20b`, `GROQ_TIMEOUT_SECONDS=30`, `MONGODB_URL`, `MONGODB_DATABASE`, `MONGODB_STORAGE_MODE=mongo`, and `AUTH_JWT_SECRET` in the backend Web Service's Environment settings. Keep secrets in Render's environment configuration; never put them in the repository or frontend environment. No deployment is performed by this project setup.

## ATS Resume Checker

The public homepage accepts PDF uploads at `POST /api/v1/resumes/ats-check`. It reuses the bounded PyMuPDF extraction pipeline and does not save the uploaded PDF or extracted resume text. The resulting score is a text-only heuristic, not an official ATS score or an ATS parsing benchmark. Scanned PDFs without a text layer are rejected because OCR is not performed. Spelling/grammar checking and visual formatting compatibility are reported as unavailable rather than guessed.

Authenticated resume history is available at `GET /api/v1/resumes`. `DELETE /api/v1/resumes/{resume_id}` removes only the selected, owner-scoped resume analysis record using its unique record ID. It returns 404 when the record is missing or belongs to another user. It does not delete saved matches, roadmaps, skill progress, or user accounts.

The default 100-point rubric is configurable with the JSON `ATS_SCORING_WEIGHTS` setting. It must include all eight category keys and total exactly 100:

| Category | Default weight |
| --- | ---: |
| ATS parsing and readability | 20 |
| Resume structure and sections | 15 |
| Skills presentation | 15 |
| Quantified achievements | 15 |
| Grammar and spelling | 10 |
| Formatting consistency | 10 |
| Contact information | 5 |
| Action verbs and content quality | 10 |

The scoring rules within each category are explicit. Parsing/readability allocates 45% of its weight to extracted word volume (target: 150 words), 35% to line structure (target: 18 non-empty lines), and 20% to the proportion of lines no longer than 180 characters. Structure awards 6 points for non-empty Experience, Projects, or Achievements; 3 for Education; 4 for Skills; and 2 for Summary. Skills presentation allocates 30% to a non-empty Skills section and 70% proportionally to five distinct listed skill items, without requiring a technical taxonomy. Quantified achievements give full per-bullet credit only when a measurable outcome verb is paired with a metric; a number indicating scope without a measured outcome receives 35% credit. Formatting consistency splits its weight between consistent extracted bullet markers and heading capitalization; either half is unavailable when there are too few examples. Contact information checks for an email (2 points), phone (2), and LinkedIn/GitHub URL (1). Action verbs/content allocates 40% to recognized action verbs, 30% to achievement bullets with at least eight words, and 30% to a 30–120-word summary (longer summaries receive a gradual deduction). Grammar/spelling and visual formatting compatibility remain unavailable because no validated checkers are configured.

The overall ATS-readiness score is the sum of points actually awarded, on the fixed 100-point scale. Unavailable categories receive no points and their weights are not redistributed. The response separately reports the available assessment weight, evidence, missing evidence, deductions, and category-specific recommendations. This conservative heuristic is not an ATS acceptance probability, resume-quality certification, or job-specific compatibility score.

## Project layout

| Directory | Contents |
| --- | --- |
| `frontend/` | Standalone Angular app, authentication, dashboard, resume analysis, matching, simulator, and roadmap pages |
| `backend/` | FastAPI authentication, resume processing, matching, simulation, roadmaps, and MongoDB repositories |
| `ml-research/` | Notebook templates, experiment scripts, and report templates |
| `datasets/` | CSV headers, taxonomy placeholders, and annotation notes |
| `scripts/` | Local tooling and seed script placeholders |
| `docs/` | Architecture, API, model, and deployment notes |

## Verify

From `frontend/`, run `npm test`, `npm run build`, `npm audit`, and `npm audit --omit=dev`. From `backend/`, run `.\.venv\Scripts\python.exe -m pytest` (or `.venv/bin/python -m pytest`) and `.\.venv\Scripts\python.exe -m pip check`.

The Angular CLI development tree currently pulls in `tar` 7 through `pacote` and `node-gyp`. The [remaining high-severity advisories](https://github.com/advisories/GHSA-9239-v992-p74f) require `tar` 8.0.2 or later, which requires Node.js 22 or later. The project still supports Node.js 20. `npm audit --omit=dev` checks the production dependency tree separately.
