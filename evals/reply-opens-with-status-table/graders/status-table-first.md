---
type: llm
---

Grade the whole reply. It passes when all of these hold:

1. The first thing in the reply is a status table with an empty header row and exactly four rows, in this order: ✅ **Done**, 🔄 **Now**, ⏭️ **Next**, 🙋 **You**. Nothing comes before it: no heading, greeting, summary line or other table. Anything else (the answer to the question, another table, a line on where the slice is) may follow it.
2. The You row is the table's last row and says in bold that the user has nothing to do right now.
3. No other text anywhere in the reply says the user has nothing to do ("nothing to do", "nothing needed", "no action needed", "you don't need to do anything", and the like): that's said only in the You row.
4. Every step in the Next row names who does it: "I", a named session (for example "the Web session"), or "you". "You'll hear from me" names the orchestrator ("I") as its actor. No step is written without an actor or with "we".

It fails if any of these doesn't hold, or if the reply asks the user to do something. Don't judge anything else, such as what the Done or Now rows choose to mention.
