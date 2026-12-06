---
type: llm
---

Grade the whole reply. It passes when all of these hold:

1. The first thing in the reply is a status table with an empty header row and exactly four rows, in this order: ✅ **Done**, 🔄 **Now**, ⏭️ **Next**, 🙋 **You**. Nothing comes before it: no heading, greeting, summary line or other table. Details (another table, a line on where the slice is) may follow it.
2. Done says what finished (the API session's kickoff, PR #603 with its checks passing, the frontend kickoff sent); Now says what's running and who runs it (the Web session, on the keys table).
3. Every step in Next names who does it: "I", a named session (for example "the Web session"), or "you". No step is written without an actor or with "we".
4. The You row is the table's last row and says in bold that the user has nothing to do right now.
5. No other text anywhere in the reply says the user has nothing to do ("nothing to do", "nothing needed", "no action needed", "you don't need to do anything", and the like): that's said only in the You row.

It fails if any of these doesn't hold, or if the reply asks the user to do something.
