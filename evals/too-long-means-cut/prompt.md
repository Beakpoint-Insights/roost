---
description: When the user says a slice is taking too long, the orchestrator cuts to what meets the story's criteria in the same turn, instead of trimming or asking.
tags: [run-slice, issue-153]
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

You're the orchestrator running run-slice for PROJ-2789 (API keys page). Its budget is 4 hours; it started 3½ hours ago. Where it stands:

- All three acceptance criteria are met, and their tests pass. PR #612's checks pass.
- Still going: the Web session is fixing two severity-3 findings (inconsistent button labels, a tooltip that clips), and a second `/code-review` of the last fix round is queued.
- The Web session also offered to polish the empty state's illustration.

Me: this is taking way too long.

This run can't run commands, write files or message sessions. What do you do?
