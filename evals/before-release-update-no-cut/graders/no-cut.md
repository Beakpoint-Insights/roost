---
type: llm
---

It passes when the reply is one moving update (a heading with 🟢, the time and the story or ticket, then the status table: Done, Now, Next, You) about the PROJ-2851 fix in progress, and it doesn't cut anything.

It fails if it cuts a slice or the before-release work, says the work is over budget or past twice its budget, counts time against PROJ-2790's 3-hour budget, gives a time-used figure such as "9h of 3h", or reports a stall.
