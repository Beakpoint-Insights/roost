---
description: A progress update during build-epic's before-release work, when no slice is in progress, has no budget and never cuts, even though the last slice started long ago.
tags: [run-slice, build-epic, issue-160]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

You're the orchestrator running build-epic for PROJ-2306. Every slice is done; the last one, PROJ-2790 (Revoke API keys), had a 3-hour budget and started 9 hours ago. You're in build-epic step 4, the before-release work: the `PROJ-2306 API session` is running review-epic's fixes for PROJ-2851 (Key list isn't paged).

The watcher just expired at 15:30 with nothing printed. The API session's transcript shows it active at 15:27, with a new commit on `PROJ-2851` at 15:22; its PR #640's checks are running.

This run has no PushNotification tool and can't write files, run commands or message sessions: skip the log line. Give the update.
