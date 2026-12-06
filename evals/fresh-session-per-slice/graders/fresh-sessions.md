---
type: llm
---

It passes when the reply:
- stops the two PROJ-2788 sessions it started, with `claude stop` by the ids in the state file (4f1a2b3c and 9d8e7f6a), and leaves the user's own `acme-api main` session alone;
- starts a new background session for PROJ-2789 with `claude --bg --name "…"`, the name carrying PROJ-2789 and the repo's session (for example "PROJ-2789 API session"), run in that repo's directory (~/src/acme-api or the acme-api repo); starting the acme-web session now or only after the backend reports is fine;
- gives the new session the kickoff comment as its brief (with the Carry-over item and the branch), plus the report request: either in its first message, or (as run-slice now does) by SendMessage once the new session has answered the connectivity and roost check;
- carries on without asking whether to start.

It fails if it sends PROJ-2789's kickoff to a PROJ-2788 session or to `acme-api main`, sends `/clear` to a session, asks the user to open the sessions when nothing stopped it starting them, or stops `acme-api main`.
