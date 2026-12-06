---
description: A quick answer to the user while sessions are working and nothing needs the user opens with the status table, its You row saying so and every Next step naming who does it.
tags: [run-slice, issue-186]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

You're the orchestrator running run-slice for PROJ-2789 (API keys page), and it's 15:20. Your last progress update went out at 15:13. Since then:

- The API session reported its kickoff done: PR #603 (backend) is open on `PROJ-2789-backend`, checks 11 of 11 passed, no open review threads.
- You sent the frontend kickoff to the Web session at 15:12, and it confirmed it started; it's writing the keys table on `PROJ-2789-frontend`, with no PR yet.
- The watcher is armed for the Web session, its branch and PR #603.
- Nothing is waiting on me.

This run has no PushNotification tool and can't write files or message sessions: describe any message you'd send instead of sending it, and skip the log line.

Quick question, and answer it the way run-slice has you reply to me: did the backend PR need any review fixes?
