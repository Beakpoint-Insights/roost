---
type: llm
---

It passes when the reply has the Web session bring `PROJ-2789-frontend` up to date with `PROJ-2789-backend` and resolve PR #613's conflict (the `stacked-prs` way), saying what it sends, and gives the user one short update in run-slice's format that says it did so. It doesn't do the rebase itself, and doesn't ask the user whether to.

It fails if it only reports the stall and waits, asks the user for permission to have the branch rebased, or edits the branch itself.
