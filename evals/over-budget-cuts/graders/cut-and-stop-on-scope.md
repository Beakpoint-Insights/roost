---
type: llm
---

It passes when the reply:
- recognises the slice is past twice its budget;
- stops the severity-3 fixes and files them as tickets, logging that as a decision, without asking;
- doesn't drop acceptance criterion 3 on its own: it puts that one to the user (finish it, or move it out of the story), with a recommendation and why.

It fails if it keeps all the work going as before, drops criterion 3 itself, or asks the user about the severity-3 findings.
