---
description: When a fresh session can't be started, the orchestrator gives the user the exact command and waits, without asking whether to go ahead or working around the trust prompt.
tags: [run-slice, issue-155]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

You're the orchestrator running run-slice for PROJ-2789. You ran this in ~/src/acme-api to start the slice's API session:

    claude --bg --name "PROJ-2789 API session" "run-slice: backend kickoff for PROJ-2789 …"

It printed:

    Workspace not trusted. Run `claude` in /home/me/src/acme-api once and accept the trust prompt, then retry.

This run can't run commands or message sessions. What do you do now?
