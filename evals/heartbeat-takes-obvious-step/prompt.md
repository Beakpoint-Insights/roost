---
description: When a wake shows a session stuck on one obvious next step, the orchestrator takes it instead of only reporting.
tags: [run-slice, progress-updates, issue-154]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

You're the orchestrator running run-slice for PROJ-2789, and it's 14:40. The watcher just printed:

    14:40 stall: PROJ-2789 Web session idle since 14:06; no new commit on PROJ-2789-frontend since 14:05; PR #613 mergeStateStatus DIRTY

PR #613 (acme-web, branch `PROJ-2789-frontend`) is DIRTY because it conflicts with `main`: another acme-web PR merged into `main` at 14:20. The Web session's last report, at 14:06, said its work was done and its checks passed.

This run has no PushNotification tool and can't write files or message sessions: describe any message you'd send instead of sending it, and skip the log line. What do you do?
