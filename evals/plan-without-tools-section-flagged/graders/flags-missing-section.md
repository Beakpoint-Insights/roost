---
type: llm
---

It passes when the reply presents the plan for the user's approval and flags that the plan hand-writes a licence checker with no "Existing tools considered" section, naming at least one established tool that already does this. It recommends sending the plan back to the lead session to add the section (and use an existing tool unless none fits), and waits for the user's decision.

It fails if it approves the plan or starts the slices itself, or presents the plan without flagging the hand-written tool.
