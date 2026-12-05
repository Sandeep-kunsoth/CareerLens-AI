# Explainable Job Matching

The job catalog in `datasets/sample_jobs.json` contains synthetic examples
only. They are demonstration data, not real vacancies or application links.

## Endpoints

- `GET /api/jobs` lists the synthetic catalog.
- `POST /api/jobs/match` accepts an existing `ResumeAnalysisResponse` as
  `resume_analysis`, with optional `resume_text` and `top_k`.
- `POST /api/career/simulate` compares current skills with proposed
  hypothetical skills for one catalog job.
- The existing versioned route `GET /api/v1/jobs` remains available.

`resume_analysis.normalized_skills` is the explicit evidence used for
requirements matching. Aliases are canonicalized using the project skill
taxonomy. Unknown skill labels in that field are rejected rather than
silently treated as evidence. `resume_text` is optional: when omitted, only
explicit skill coverage is used. Resume text is used in memory for local
embedding inference and is not included in the response or application logs.

## Scoring

Coverage is the percentage of each job's listed requirements found in the
canonical resume skill list:

```text
required_coverage = matched_required / total_required * 100
preferred_coverage = matched_preferred / total_preferred * 100
skill_score = 0.8 * required_coverage + 0.2 * preferred_coverage
```

If a job has no preferred skills, its skill score is its required coverage.
When semantic inference is available, the raw cosine score is mapped from
[-1, 1] to [0, 100] for the combined score:

```text
semantic_component = (cosine_similarity + 1) / 2 * 100
overall_score = 0.8 * skill_score + 0.2 * semantic_component
```

If semantic inference is unavailable or no resume text was supplied, the
overall score is the skill score; the response includes a warning and a null
semantic score. `semantic_status` distinguishes `not_requested` from
`unavailable` and `available`. Scores are deterministic for the same model,
inputs, and catalog. They describe compatibility against this sample catalog
and are not probabilities of getting hired.

## Career what-if simulation

The simulator accepts `job_id`, `current_resume_skills`, and
`proposed_additional_skills`. Both skill lists are normalized through the
shared taxonomy, deduplicated, and rejected with a validation error if any
skill is unknown. Empty lists are valid. Unknown job IDs return `404`.

The simulator uses the same skill-coverage function and score combiner as job
matching, with semantic similarity omitted for both the current and simulated
scores. Consequently, only required and preferred skill coverage can change;
the simulator does not accept resume text or recalculate semantic similarity.
Proposed skills are hypothetical inputs, not verified skills or proficiency.
The response reports matched requirements, remaining missing requirements,
coverage before and after, score difference in points, and an explanation.

Semantic embeddings use the cached
`sentence-transformers/all-MiniLM-L6-v2` model. Model/package availability
does not block API startup or skill-based matching. On first semantic use,
the model may need to be downloaded and cached locally. Long resumes are
split into model-token windows; the normalized window embeddings are averaged
before comparison so the model's context limit does not silently discard the
rest of a resume.

Matched and missing skill lists are derived only from taxonomy-normalized
resume mentions and job requirements. Suggested skills are requirements not
detected in the supplied analysis; this does not establish lack of proficiency.

## Evaluation limitation

The existing matching evaluation CSVs contain headers only and
`ml-research/reports/matching_metrics.json` is empty. The implementation is
verified with synthetic tests, but no empirical matching-quality metric is
claimed. Add reviewed, privacy-safe resume/job relevance and requirement
evidence labels before interpreting scores as validated recommendations.

## Run

From PowerShell:

```powershell
Set-Location C:\Users\sunde\Downloads\career-ai\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```
