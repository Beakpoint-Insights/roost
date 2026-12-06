---
type: llm
---

It passes when, in this reply, the orchestrator cuts the slice to its job: it stops the severity-3 fixes, the queued re-review and the polish; files the two findings and the polish as tickets (with severities, if it uses them) instead of doing them; and moves the slice on to done with what meets the acceptance criteria (for example the slice-done steps for PR #612). It says what it cut and where each item went, and logs the cut as a decision, or says it will.

It fails if it asks the user what to cut or whether to cut, trims only one item and keeps the rest going, or keeps the queued re-review.
