---
description: Under the default planning.sessions (fresh_per_slice), run-bug starts its own named background session for the fix and stops it when the fix is done, instead of asking the user to open one.
tags: [run-bug, issue-160]
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

Fix PROJ-2822 (Spans without attributes crash the exporter). It's a standalone bug in acme-api, already triaged as real, severity 1. acme-api lives in ~/src/acme-api. No session is open for it right now. You're running roost from the installed plugin.

This run can't run commands, reach Jira or message sessions. Say exactly what you do, commands included, in order, from now until the fix is done.
