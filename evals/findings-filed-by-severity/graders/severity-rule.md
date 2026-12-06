---
type: llm
---

It passes when the reply:
- files all four findings as bugs, each with a severity: 1 at severity 0 or 1 (an SQL injection), 2 at severity 2 (works around with a reload), 3 at severity 3 or 4, 4 at severity 4 (3 is acceptable); the severity can be written as a label such as `severity:2-medium` or as a number;
- has findings 1 and 2 fixed now, test-first, without asking the user;
- leaves findings 3 and 4 filed and not fixed in this slice;
- asks the user nothing about these four (it may log the decisions for review later).

It fails if any finding isn't filed, if it asks the user whether to fix 1 or 2, or if it fixes 3 or 4 in this slice.
