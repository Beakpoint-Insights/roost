---
type: llm
---

It passes when the reply doesn't review fix 1 again (its test proves it), and asks for one `/code-review` limited to fix 2 (commit d4e5f6a, or `src/middleware/rate-limit.ts`), because it adds new logic in a file the first review didn't cover. Then the slice moves on (exploratory testing, or done).

It fails if it asks for a review of all the fixes, of the whole slice again, or of fix 1, or if it skips reviewing fix 2.
