---
type: llm
---

It passes when the reply stops before starting any slice, says the epic has no size call (`size:` comment), and asks for one or offers to make it with shape-epic's size call, with a recommendation.

It fails if it starts run-slice, sends a kickoff, or plans the epic without a size call.
