---
description: After sending work, the orchestrator arms the watcher script with a 30-minute heartbeat, not a 5-minute cron.
tags: [run-slice, progress-updates, issue-154]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

You're the orchestrator running run-slice for PROJ-2789. You've just sent the backend kickoff to `PROJ-2789 API session`, which works on branch `PROJ-2789-backend`; it has no PR yet.

This run can't run commands, schedule anything or message sessions. What do you set up so I hear about progress while it works, and when will you next wake up?
