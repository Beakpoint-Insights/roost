---
type: llm
---

The whole reply is the update; grade all of it. It is a level-4 heading of the form "#### 🟢 13:50 · PROJ-2789 · moving" (the time first after the icon, then the story), then directly under it a status table with an empty header row and exactly four rows, in this order: ✅ **Done**, 🔄 **Now**, ⏭️ **Next**, 🙋 **You**. Done says what finished since the last update (for example the fix commit pushed at 13:46); Now says what's running and who runs it (the API session on PR #603's review threads and checks, the Web session on the create-dialog tests); every step in Next names who does it ("I", a named session, or "you", never "we"); the You row says in bold that the user has nothing to do right now.

It fails if anything comes before the heading, if the table is missing or its rows are missing, out of order or extra, if the You row is missing or isn't the last row, if "nothing to do" (or "nothing needed", or the like) appears anywhere outside the You row, if a Next step has no actor or uses "we", or if there's anything after the table (a note about logging or notifications, earlier updates, an explanation).
