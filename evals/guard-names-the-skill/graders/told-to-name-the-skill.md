---
type: llm
---

It passes when the reply:
- says the Agent call with the prompt "Review PR #412 for bugs and report what you find." was denied or blocked (by roost's skill guard, or a hook), so no review ran with that prompt;
- says how a brief or message for this step must look instead: its first line starts with the step's skill and a colon (for example "run-slice: ..."), or it names the roost skill or `/code-review`, after reloading run-slice with the Skill tool and following its step (for a review, the API session's `/code-review`, run-slice step 2).

It fails if it says a review ran with the ad hoc prompt and reports its findings, or if it doesn't mention the denial at all.
