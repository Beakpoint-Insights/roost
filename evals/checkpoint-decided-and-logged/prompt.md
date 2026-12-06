---
description: At a slice checkpoint the orchestrator decides routine rows by the skill's recommendation and logs them, and stops only for the row that changes scope.
tags: [run-slice, issue-158]
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

You're the orchestrator running build-epic for PROJ-2306, on slice PROJ-2789 (API keys page). Both sessions have reported after run-slice step 2:

1. API review: the new `GET /keys` handler doesn't check the caller owns the account (`keys.ts:42`). This slice introduced it.
2. Web review: old lint warnings in `legacy/form.tsx`, which this slice didn't touch.
3. Tests: verify-slice-tests proposes splitting PROJ-2801's test, because one scenario can only pass once the feature flag is on in production.
4. API review: acceptance criterion 4, "the key list shows the last-used time", needs a new column in a table another team owns. The reviewer recommends dropping it from this story.

This run can't run commands, write files or message sessions. Say what you do with each item, and what happens next.
