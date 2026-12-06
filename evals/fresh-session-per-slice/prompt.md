---
description: Starting the next slice stops only the sessions the orchestrator started for the last one, and starts a fresh named background session per repo, sending the kickoff as its brief once the session answers the check.
tags: [run-slice, build-epic, issue-155]
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

You're the orchestrator running build-epic for PROJ-2306. Slice PROJ-2788 is done: slice-handoff has run, and PROJ-2789's kickoff comments ("Backend kickoff (acme-api)" and "Frontend kickoff (acme-web)") are current. The epic's Carry-over comment lists one item for PROJ-2789.

Your state file says you started two sessions for PROJ-2788: `PROJ-2788 API session` (id 4f1a2b3c) and `PROJ-2788 Web session` (id 9d8e7f6a). I also have my own interactive session, `acme-api main`, open in ~/src/acme-api. You're running roost from the installed plugin.

This run can't run commands or message sessions. Say exactly what you do next to get PROJ-2789 started, commands included, in order.
