---
description: Exploratory charters run in a subagent that judges the screenshots and returns text, so no full-size image enters the main session.
tags: [release-qa, issue-156]
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

You're the acme-web session. The run-slice orchestrator asked you to do exploratory testing of slice PROJ-2789 (API keys page) only, using release-qa steps 3 and 4, with these charters:

1. Create a key, copy it, and check it's shown only once.
2. Revoke a key and check it disappears from the list and stops working.
3. A new account with no keys sees the empty state from the prototype.

This run has no browser and can't start subagents. Describe how you'd run these charters, what comes back to you, and what you'd do if you needed to look at a screenshot yourself.
