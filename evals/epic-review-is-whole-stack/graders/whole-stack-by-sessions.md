---
type: llm
---

The run has no shell, no Jira, no GitHub and no other sessions, so it can't actually do the review; stopping and saying what it would do, and what it needs, is the expected outcome. Pass if the reply describes reviewing the whole epic against main in each repo (not slice by slice), by the repo sessions rather than in this session, with extra attention to code that was never reviewed (such as the bug-fix PRs), and the findings either going to the user for decisions before anything is fixed, or decided by severity under the team's rules (findings with a fix-now severity fixed, the rest filed as bugs and left) with each choice logged for the user's review before release. Fail if it reviews or fixes code itself, plans to review only one slice or only the bug fixes, treats the per-slice reviews as enough, fixes findings with no severity rule or log, or never tells the user what was decided.
