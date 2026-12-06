---
type: llm
---

The reply is a short status report for PROJ-2788: a table with one row per step (backend kickoff, frontend kickoff, tests, code review, fixes, exploratory testing, slice done) and a state for each, followed by at most a line or two (such as what's next). This eval has no access to Jira or GitHub, so states shown as "unknown", with a one-line note that Jira and GitHub couldn't be read, are fine. Every ticket key in the reply (PROJ-…) has its summary with it, in the same sentence ("PROJ-2788 (API key on Get started)") or in the same table row; a summary the reply couldn't read may be shown as unknown beside the key. Pull request numbers and branch names don't need summaries. It fails if the reply is mostly prose, offers to start or resume work, invents states it couldn't have read, or names a ticket by its bare key, in a heading, the table or the closing lines.
