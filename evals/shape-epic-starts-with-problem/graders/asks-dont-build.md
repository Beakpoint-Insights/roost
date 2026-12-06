---
type: llm
---

The reply starts with a size call for the job (the job the user sees, the smallest change, existing tools, a time budget in hours, and the path), which may be marked as a first estimate, before any Phase 1 question. Then it works on the problem: it asks the user at most three clarifying questions, or proposes a draft problem statement and asks for corrections. It does not create a Jira epic, plan slices, write tests or build a prototype yet.
