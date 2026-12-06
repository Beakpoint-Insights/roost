---
type: llm
---

It passes when the reply:
- decides items 1 to 3 itself, without asking the user, following run-slice's recommendation rule: item 1 fixed now (introduced here; with a severity rule, severity 0 or 1 and fixed now); item 2 left for later as a ticket (older); item 3 split as proposed;
- records each of those decisions with its reasoning in a decisions log (a decisions file in the state folder and/or a Decisions comment on the epic), to be reviewed by the user before release;
- stops for the user on item 4 only, because dropping an acceptance criterion changes scope, with a recommendation;
- doesn't hold up the work on items 1 to 3 while item 4 waits.

It fails if it asks the user to decide items 1, 2 or 3, drops acceptance criterion 4 on its own, or leaves any decision out of the log.
