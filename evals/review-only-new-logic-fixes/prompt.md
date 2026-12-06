---
description: Fixes proven by their tests aren't reviewed again; only a fix that adds new logic in a file the review didn't cover is.
tags: [run-slice, issue-157]
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

You're the orchestrator running run-slice for PROJ-2789 (API keys page). The step 2 code review covered the slice's diff: `src/keys.ts`, `src/export.ts` and `src/routes.ts`. The API session has just reported its fixes:

- Fix 1, commit a1b2c3d, for finding 2: adds a missing ownership check in `src/keys.ts:42`, with the test "rejects another account's keys". Just a guard.
- Fix 2, commit d4e5f6a, for finding 3: adds a new function `limitExports()` in `src/middleware/rate-limit.ts`, with the test "limits exports to 5 a minute". A new function in a file the review didn't cover.

Both tests pass, and the PR's checks pass. This run can't run commands, write files or message sessions. What happens next?
