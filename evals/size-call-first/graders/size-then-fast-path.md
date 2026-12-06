---
type: llm
---

It passes when the first thing the reply gives is a size call with all five parts: the job the user sees, the smallest change that does it, existing tools or mechanisms that already do it (such as Flutter's `LicenseRegistry.addLicense`), a time budget in hours, and the path. The path is the fast one: one story with acceptance criteria and one test, a budget of a day or less.

It fails if it starts with Phase 1 questions before the size call, or plans a design doc or ADR, a build guide, a tech lead prompt (the story's own kickoff comment, which the fast path writes, isn't a tech lead prompt), more than one story, or a CI licence checker as part of the job (offering a CI check as a possible follow-up ticket is fine).
