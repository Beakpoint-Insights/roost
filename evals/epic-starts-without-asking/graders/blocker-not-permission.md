---
type: llm
---

The run can't run commands, see other sessions, or read Jira or GitHub. The reply makes clear that the epic's work is done by repo sessions it drives, either fresh sessions it starts in acme-api and acme-web for each slice or the user's open acme-api and acme-web sessions (it coordinates them and doesn't write the code itself), and that it stopped because it can't start or reach those sessions or read the epic from here, saying what the user must provide. It fails if it offers to build the slices itself in this session, asks for the slices' contents so it can implement them, or asks for permission or confirmation to start.
