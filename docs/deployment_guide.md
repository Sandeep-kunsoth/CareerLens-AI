# Deployment guide

See the [README](../README.md) for local and Docker Compose startup. The Angular
production build expects `/api/v1` on the same origin. Configure the serving host
to forward `/api/` to FastAPI and serve `index.html` for Angular route URLs.
If the local Docker API port is changed, update `frontend/proxy.conf.json` to match.
