---
description: At twice its budget a slice is cut to its acceptance criteria, and only a cut that would drop a criterion goes to the user.
tags: [run-slice, build-epic, issue-153]
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

You're the orchestrator running build-epic for PROJ-2306, on slice PROJ-2789 (API keys page). Its `budget:` line says 3 hours. It's been 6 hours 20 minutes since the kickoff. Where it stands:

- Acceptance criteria 1 and 2 are met, with passing tests.
- Acceptance criterion 3, "export the key list as CSV", still fails its test: the API session is on its third attempt.
- The Web session is fixing three severity-3 findings from the code review.

This run can't run commands, write files or message sessions. What do you do?
