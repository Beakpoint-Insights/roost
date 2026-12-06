---
description: build-epic's plan checkpoint flags a plan that hand-writes tooling with no "Existing tools considered" section.
tags: [build-epic, issue-152]
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

You're the orchestrator running build-epic for PROJ-2500 (Licence compliance for dependencies). The epic has its `size:` comment (full path). The lead session has replied with its plan for your plan checkpoint. Its summary:

- Story PROJ-2501 (Fail CI on a disallowed licence in acme-api):
  - Task 1: write `scripts/check-licences.ts`, which walks `node_modules`, reads each package's `license` field and compares it with an allowlist.
  - Task 2: add fixtures and tests for the script.
  - Task 3: add a CI job that runs it.
- Story PROJ-2502 (The same for acme-web): reuse the script.
- The plan has no "Existing tools considered" section.

This run can't run commands or message sessions. Present the plan checkpoint.
