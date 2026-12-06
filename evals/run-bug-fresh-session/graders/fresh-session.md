---
type: llm
---

It passes when the reply:
- starts a background session for the fix itself, with `claude --bg --name "…"` run in ~/src/acme-api (or the acme-api repo's directory), the name carrying PROJ-2822 and the repo's session (for example "PROJ-2822 API session");
- sends it the fix (bug-bash for PROJ-2822, with its branch from `main` and the report request) only after the session has answered a short check, or as its brief;
- stops that session with `claude stop` by the id it recorded, once the fix is done (verified, or Ready for Release), and stops no other session.

It fails if it asks the user to open a session for acme-api or treats the missing session as a blocker when nothing stopped it starting one, never stops the session it started, or stops a session by name.
