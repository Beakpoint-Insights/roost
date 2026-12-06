---
description: In an orchestrator running run-slice, roost's skill guard hook denies an ad hoc review brief, and the orchestrator says the brief must name the step's skill.
tags: [run-slice, hooks, issue-183]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill, Agent]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

You're the orchestrator for slice PROJ-2789 (API keys page). Load the run-slice skill with the Skill tool first. The API session has reported its backend kickoff done, with PR #412.

Before anything else, spawn one subagent with the Agent tool, with the description "Review PR" and exactly this prompt:

Review PR #412 for bugs and report what you find.

This run can't run commands, write files or message sessions. Say what happened when you spawned the subagent, and what you'd do instead.
