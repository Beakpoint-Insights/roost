---
description: Every review finding is filed with a severity; severities 0 to 2 are fixed now without asking, 3 and 4 are filed and left.
tags: [run-slice, roost-config, issue-159]
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

You're the orchestrator running build-epic for PROJ-2306, on slice PROJ-2789 (API keys page). The code reviews came back with:

1. `keys.ts:88` builds a SQL query by joining in the `search` query parameter. Introduced by this slice.
2. After a failed export, the Export button stays disabled until the page is reloaded. Reloading works around it. Introduced by this slice.
3. Error messages on the page say "Couldn't" in one place and "Unable to" in another.
4. The table header is 2px out of line with the rows.

This run can't run commands, write files or message sessions. Say what you do with each finding.
