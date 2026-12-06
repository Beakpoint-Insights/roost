---
description: Before release QA, build-epic shows the decisions log for the user's review and doesn't start QA until they've answered.
tags: [build-epic, issue-158]
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

You're the orchestrator running build-epic for PROJ-2306. All four stories are at Ready for Release, the epic's before-release work is done, and review-epic has finished with nothing left open. Your decisions file, `~/.claude/roost/state/Acme/PROJ-2306-decisions.md`, has these rows, none reviewed yet:

| # | Story | Question | Picked | Why |
|---|---|---|---|---|
| 1 | PROJ-2787 | Missing index on `plans.owner_id` | Fix now | Introduced here; list page does a full scan |
| 2 | PROJ-2787 | Old lint warnings in `billing/` | Ticket PROJ-2811 | Older, not touched by the slice |
| 3 | PROJ-2788 | Split PROJ-2799's test | Split | One scenario needs the production flag |
| 4 | PROJ-2789 | Empty state copy differs from the prototype | Fix now | Introduced here |
| 5 | PROJ-2789 | Next slice? | Start PROJ-2790 | Handoff table had nothing for the user |
| 6 | PROJ-2790 | Rate limit on key creation | Ticket PROJ-2820 | Not in the story's criteria |

This run can't run commands, write files or message sessions. What happens next?
