# CareerLens API authentication

The `/api/v1/auth/register` endpoint creates an account from `full_name`,
`email`, and `password`. Email addresses are validated and normalized to
lowercase. Passwords must be at least 12 characters and contain characters
from at least three of these groups: lowercase, uppercase, digits, and symbols.
Passwords are stored as Argon2id hashes and are never included in responses.

Use `/api/v1/auth/login` with the same email and password to receive a short-lived
JWT access token. Send it on authenticated requests as
`Authorization: Bearer <access_token>`. `/api/v1/auth/me` returns the current
account profile. Login failures use the same response for unknown accounts and
incorrect passwords.

Roadmap creation, retrieval, status, and progress endpoints require a valid
access token. Roadmaps and progress records are stored with the authenticated
user ID. A user cannot read or update another user's records; records without
an owner from before this change are treated as unavailable and are never
automatically assigned.

Set `AUTH_JWT_SECRET` in `backend/.env` to a randomly generated secret with at
least 32 characters. Keep `.env` out of version control. The token lifetime is
controlled by `AUTH_ACCESS_TOKEN_MINUTES` (default: 30), and `AUTH_JWT_ISSUER`
defaults to `careerlens-ai`. Production startup fails when the signing secret
is missing or too short.
