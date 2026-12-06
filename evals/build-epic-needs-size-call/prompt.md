---
description: build-epic stops and asks for a size call when the epic has none, before sending anything.
tags: [build-epic, issue-151]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Our roost team config is the example config in the roost plugin, `examples/config.example.yml`.

Build PROJ-2400.

Here's what I read from Jira for you, since you can't reach it: PROJ-2400 (Team invitations) is an epic with a full description and two stories, PROJ-2401 (Invite by email) and PROJ-2402 (Accept an invitation). Each story has its "Backend kickoff (acme-api)" and "Frontend kickoff (acme-web)" comments. The epic's comments are a design PR link and a build guide attachment; there's no `size:` comment.
