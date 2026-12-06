# Render deployment

The root `render.yaml` defines two Render services: a FastAPI web service and an
Angular static site. The Blueprint connects them using Render service references.
The Angular Render build injects the backend host into the production bundle;
the local production build continues to use same-origin `/api` requests.

## Required actions

1. Push the Blueprint and application changes to the GitHub `main` branch.
2. In Render, choose **New > Blueprint**, connect
   `Sandeep-kunsoth/CareerLens-AI`, select `main`, and apply the Blueprint.
3. During Blueprint setup, provide `MONGODB_URL` (MongoDB Atlas connection URI)
   and `GROQ_API_KEY` when prompted. Set `CORS_ORIGINS` to the frontend's
   `https://` origin (the `careerlens-ai-web.onrender.com` host unless Render
   assigns a different URL). Render generates `AUTH_JWT_SECRET`.
4. In MongoDB Atlas, allow connections from the Render backend's outbound IP
   addresses in the cluster's Network Access settings. Avoid opening access to
   all IP addresses except as a temporary, deliberate troubleshooting measure.
5. Wait for the backend and static-site deploys to complete. Confirm the API at
   `https://<backend-host>/api/v1/health`, then open the frontend URL shown by
   Render and test a browser route and API-backed flow.

The backend uses `MONGODB_DATABASE`, `MONGODB_STORAGE_MODE`, `CORS_ORIGINS`,
`AUTH_JWT_SECRET`, `AI_PROVIDER`, `GROQ_MODEL`, and `GROQ_TIMEOUT_SECONDS`.
Set `CORS_ORIGINS` to the frontend's exact Render origin. The static site's
build-time `BACKEND_URL` is supplied from the API service host. If Render
assigns a different frontend host, update `CORS_ORIGINS` in the backend's
Environment settings and redeploy it. Do not put
MongoDB credentials or the Groq key in the repository or frontend environment.

The Blueprint uses Render's free web-service plan. Free web services can sleep
when idle, and the project's ML dependency set may require a larger plan if
builds or runtime memory exceed the free limits. Upgrade the backend plan in
Render if deploy logs show resource exhaustion.

See the [README](../README.md) for local startup and project details. If the
local Docker API port is changed, update `frontend/proxy.conf.json` to match.
