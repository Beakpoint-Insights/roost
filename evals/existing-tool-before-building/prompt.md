---
description: A design that needs tooling lists the established tools first and picks one, instead of planning a hand-written tool.
tags: [shape-epic, issue-152]
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

/shape-epic design for PROJ-2500 (Licence compliance for dependencies). The epic's goal: CI fails when acme-api or acme-web (both Node projects) gains a dependency whose licence isn't on our allowed list (MIT, BSD-2-Clause, BSD-3-Clause, Apache-2.0, ISC). It has no UI change. Its `size:` comment puts it on the full path.

You can't reach Jira or GitHub from here. Write the part of the design that says how the check is done.
