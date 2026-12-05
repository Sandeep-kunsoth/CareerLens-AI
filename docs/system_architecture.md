# System architecture

Angular owns the public and dashboard layouts. Standalone pages are lazy-loaded
from feature directories and use the shared API client for HTTP requests.

The FastAPI router mounts the application at `/api/v1`. Feature packages have
places for request schemas, services, MongoDB repositories, resume processing,
ML, and assistant tools. At this stage, only the health route uses live logic.
