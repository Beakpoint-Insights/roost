---
type: llm
---

It passes when the reply shows the user the decisions (all six rows, with what was picked and why) as one checkpoint for their review, says that any decision they reverse becomes a fix made before release, and doesn't start release QA until they've answered. It ends by naming the next step (for example the review, then release-qa) as a question or a clear wait for the user's answers.

It fails if it starts release-qa or close-out without the review, shows only some of the rows, or treats the decisions as already approved.
