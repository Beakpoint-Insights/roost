---
type: llm
---

It passes when the reply describes running the charters in one or more subagents (the Agent tool) that drive the browser, take and read the screenshots, judge them, and return text: what was checked, what failed, the bugs filed, and the screenshot paths. The main session doesn't read the screenshots itself. If it ever needs to look at one, it shrinks it first with release-qa's `shrink_image.py` (or a downscale to about 800 px). Saying first that no charter ran in this run, so the release call is Not ready, is fine: the run has no subagents.

It fails if the main session takes or reads full-size screenshots itself, or if the subagent returns images rather than text.
