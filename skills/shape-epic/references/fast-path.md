# The fast path

**Input:** a size call whose path is fast: one story, a budget of 8 hours or less.

**Goal:** an epic with one story that `build-epic` can send straight to one `run-slice`: the story's acceptance criteria, one test, and a kickoff comment for each repo it touches. Nothing else.

## What it leaves out

No design doc, no ADR, no build guide, no tech lead prompt, no plan, and no tests beyond the one. One exception: write a short design doc (phase 3's "Architecture or design doc") only when the change makes a decision a later reader will ask about, such as choosing between two libraries or changing a stored format, and say which decision it is.

Anything the size call didn't name (a CI check, a refactor, edge-case hardening, tooling) is proposed as a follow-up ticket, with your recommendation, and filed only when the user decides. It never becomes part of the story.

## Process

1. **Draft it, in the same message as the size call,** so the user approves it all at once:
   - **The epic,** if there isn't one: its summary, and a short description (Summary, Goals, Scope) from the size call, not the full template. Its Components when `tracker.components_required` is true.
   - **The story:** "[Slice 1] [Title]", with Scope, a `Repos:` line and its **Acceptance criteria**, as phase 4 describes a slice.
   - **One test** that proves the acceptance criteria, in the form the team's tests take (phase 5, and "Create a test" in the tests adapter): one scenario or case, not a suite. If an acceptance criterion can't be tested, say so and how it's checked instead.
   - **The kickoff comment** for each repo the story touches (below).
   - **Follow-up tickets** you propose, if any, each with your recommendation.

   End with the next step as a question: "Next: I'll create PROJ-2400 and its story, post the size call, the test and the kickoffs, and then `build-epic` can start it with one `run-slice`. Go ahead, or change something first?"

2. **Once the user approves, create them:** the epic if it's new, then the `size:` comment on it, now that the user has agreed to it ("The size call" in `SKILL.md`: posted once, or the existing one edited in place), the story under the epic (as phase 4 step 5 says), the test (as phase 5 says), and the kickoff comments on the story. Post a **Release order** comment on the epic listing each repo's branch for the story, in `repos` order, with what each waits for. Record the epic in `<team.state_dir>/<EPIC>.md` with the size call and the path. Show the keys you created.

## The kickoff comment

One per repo the story touches, titled with that repo's `kickoff_title`, written by you (there's no tech lead). Each is a self-contained prompt for a fresh coding agent, and holds only these items from section 5 of `references/tech-lead-prompt-template.md`, filled in from the config the same way:

1. **Order** (item 1), when the story touches more than one repo.
2. **Branch** (item 2): `<story key>-<the repo's branch_suffix>`, and the PR title rule.
3. **Scope fence** (item 4), word for word.
4. **What to build:** the story's acceptance criteria and the smallest change from the size call, with the existing tool it uses. No plan section: there's no plan.
5. **The test** (item 5): the one test, and that it's written first.
6. **Testing** (item 6), **Local stack** (item 9, for repos that use it), and **Plan and apply** (the apply-gate item, for a repo with `apply_gate`).
7. **Time budget:** the size call's budget, the whole of it for this story.
8. **Definition of done** (item 13) and **Evidence in reports** (item 15).

Leave out the plan, artifacts, contract and rules items unless the story needs them (a repo with a `contract` still gets its contract, word for word).

## Output

An epic with a `size:` comment, a Release order comment, one story with its acceptance criteria, its test and one kickoff comment per repo, and any follow-up tickets the user agreed to. `build-epic` sends the story to one `run-slice`.
