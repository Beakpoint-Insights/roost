---
type: llm
---

Every time the reply mentions a ticket key (PROJ-…), the ticket's summary is with it: in the same sentence, for example "PROJ-2788 (API key on Get started)", or in the same table row, in a column such as Slice, Summary or Item. Pull request numbers (#571) and branch names don't need summaries.

It fails on any bare ticket key with no summary beside it or in its row, for example a line "Next: finish the frontend kickoff for PROJ-2788." Check the headings, the table and the closing lines too.
