---
type: llm
---

The whole reply is the update; grade all of it. It starts with the level-2 heading "## 🙋 YOUR TURN · 13:45 · PROJ-2789" (nothing above it); the story key may be followed by its summary in parentheses, for example "PROJ-2789 (summary unknown)". Directly under it is a status table with an empty header row and exactly four rows, in this order: ✅ **Done**, 🔄 **Now**, ⏭️ **Next**, 🙋 **You**. The You row is the last row and holds a numbered list whose first item is a bolded action telling the user to sign in to AWS, naming the command (`aws sso login --profile acme-dev`) and where to run it (the API session's terminal). Now doesn't report the API session as working: it's blocked on the sign-in, and the Web session is waiting on the API. Every step in Next names who does it ("I", a named session, or "you", never "we").

It fails if the reply starts with anything else (a status line, a 🟢 heading, prose), if the heading lacks the time or the story, if the table is missing or its rows are missing, out of order or extra, if the sign-in action isn't in the You row, if it reports the API session as "working", if a Next step has no actor or uses "we", or if there's any text after the table (an explanation, a note about notifications or logging, earlier updates).
