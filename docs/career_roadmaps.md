# Career Roadmaps and Skill Progress

## Endpoints

- `POST /api/v1/roadmaps` creates and saves a roadmap from `target_job_id` and
  `current_resume_skills`.
- `GET /api/v1/roadmaps/{roadmap_id}` retrieves a saved roadmap.
- `GET /api/v1/roadmaps/{roadmap_id}/status` summarizes planned, learning, and
  self-reported completed skills and milestones.
- `GET /api/v1/progress/{roadmap_id}` retrieves per-skill progress.
- `PATCH /api/v1/progress/{roadmap_id}` updates one skill using `skill_name`,
  `status` (`planned`, `learning`, or `completed`), and
  `milestone_completed`.

Unknown job or roadmap IDs return `404`; invalid skill names or progress states
return `422`. A planned skill cannot have a completed milestone.

## Roadmap generation

The generator uses the existing job-matching engine against the selected
catalog job. Already-known normalized skills are excluded. Missing required
skills are listed before missing preferred skills; within each group, the
catalog order is preserved. Required skills have high priority and preferred
skills have medium priority.

Learning activities and milestones are generic practice suggestions tied to
the target job, not claims about external courses or resources. The current
taxonomy does not define prerequisite relationships or learning-duration
rules, so prerequisites are empty and estimated durations are `null`.
Roadmaps do not infer proficiency or promise employment outcomes.

## Progress semantics

New roadmap skills start as `planned`. Progress changes record a UTC
`updated_at` timestamp. Setting a skill to `completed` records
`completion_source: "self_reported"`; it does not mark proficiency as verified.
Marking a milestone complete separately records
`milestone_completion_source: "self_reported"`.
Completion percentage is the percentage of roadmap skills marked completed,
rounded to two decimal places. An empty roadmap has 0% completion.

## Persistence

The MongoDB repository uses the existing `roadmaps` and `progress` collections
and reads `MONGODB_URL` and `MONGODB_DATABASE` through the existing settings.
It inserts roadmap/progress documents and updates only the selected progress
entry; it does not drop or replace collections.

The repository factory does not silently fall back to memory in `mongo` mode.
It requires `MONGODB_URL`. Setting `MONGODB_STORAGE_MODE=memory` explicitly
enables process-local storage for development. Tests inject a fresh in-memory
repository per test. Atlas credentials are not configured in this workspace,
so production persistence and Atlas connectivity have not been verified.

At startup, a configured MongoDB URL is pinged and the roadmap/progress
indexes are created before the application accepts requests. If MongoDB cannot
be reached, startup fails clearly instead of continuing with an unavailable
database. Configuration and credentials must come from environment variables;
never commit or log credentials.

Authentication and roadmap ownership are not implemented in these endpoints.
Add authorization and user-to-roadmap ownership checks before exposing saved
roadmaps to multiple users.
