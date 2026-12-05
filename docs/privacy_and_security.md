# Privacy and security

CareerLens saves resume analysis metadata, including the source filename, classified category, normalized skills, and sampled skill mentions. It discards the uploaded PDF and full extracted text after analysis. Saved match results, roadmaps, and progress belong to the authenticated account and their queries filter by account ID.

Passwords are stored as Argon2id hashes. The API verifies the signature and expiry of bearer tokens. Browser sign-out clears the local session and workspace. Issued access tokens expire according to `AUTH_ACCESS_TOKEN_MINUTES`.

The assistant sends the current question and a limited summary of the selected roadmap and self-reported progress to Gemini. It discards chat messages when the browser page is closed or reloaded.
