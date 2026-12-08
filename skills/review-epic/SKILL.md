---
name: review-epic
description: Review a whole epic's code before it's released, in every repo it touches, against main. Each repo's session runs /code-review at high effort on everything the epic's stack changes, and the lead repo's session also runs /security-review, looking for what slice-by-slice reviews miss (how the slices interact, fixes layered on fixes, code that was never reviewed). By default (`bugs.file_all`), every finding is filed as a bug with a severity from 0 to 4 under the epic, severities 0 to 2 (`bugs.fix_now_severities`) go to the owning session to be fixed without asking, the rest are left filed, and each choice is logged as a decision; with `bugs.file_all` off, findings come back to one checkpoint for the user's decisions (fix now, ticket for later, skip). Use before release QA (build-epic calls it), before merging a big stack, or when the user asks "has this epic been reviewed?" or "review the whole epic". Run it from a separate orchestrator session, like run-slice.
---

# Review Epic

Slice reviews look at one slice against the slice below it, and bug fixes added after a slice's review often get none. Nothing looks at the epic as a whole, the way it will merge. This skill does, once, before release.

Talk to the repo sessions exactly as `run-slice` describes. You never review, edit or test any repo yourself. With `planning.sessions: fresh_per_slice` (the default), the sessions are `build-epic`'s `<EPIC> <repo.session>` ones; start any that isn't there the way `run-slice` step 0 does, with that name. Under `build-epic`, leave stopping them to it. Run on its own (no `build-epic` running), record each session you start (its id, name and directory) in `<team.state_dir>/<EPIC>-review.md`, and stop each with `claude stop <id>`, by that id, once its fixes are done and the user has answered the review at the end (Report); never stop a session you didn't start. With `reuse`, they're the user's open sessions.

**First, load the team config with `roost-config`.** **Every reply you give the user opens with the status table** ("The status table" in `roost-config`: Done, Now, Next, You), a quick answer to a question included: the answer goes below the table.

## Inputs

- **EPIC:** the epic's ticket key.

## 1. Know what was and wasn't reviewed

List every PR on the epic's stacks in every repo (the epic's **Release order** comment, or `gh stack`), and for each, how it was reviewed:

- GitHub reviews (`gh pr view <n> --json reviews`): Copilot, the Claude app, people;
- `/code-review` runs recorded in run-slice's state files (`<team.state_dir>/STORY.md`) or the stories' `run-slice checkpoint:` comments;
- none.

Mark the PRs that were never reviewed, and fixes made after a slice's review. The sessions should look hardest there.

## 2. Ask for the reviews

Send each session one message (they can all run at once):

- **The scope:** every change the epic makes in that repo: `main...<the top branch of the epic's stack in that repo>` when it stacks; without stacking, every PR of the epic's in that repo, merged or open (from the Release order comment), from the commit before the first one merged to the newest.
- **Run** `/code-review` at **high** effort, with the repo's `review_focus` if it has one. The lead repo's session (`planning.lead_repo`) also runs `/security-review`, since epics touch sign-up, keys, payments and data more often than not. If another repo holds server code, or has `apply_gate` (identity, network exposure and secrets live there), its session runs it too.
- **For a repo with `apply_gate`,** review the plans applied during the epic too: what was destroyed or replaced, what's reachable from outside, permissions wider than needed, and whether a fresh plan against each environment shows no changes.
- **Focus on what slice reviews miss:** how the slices interact end to end; fixes layered on fixes; secrets, tokens and authorization across the whole flow; data and migrations; concurrency; error paths and accessibility across the flow; duplicated code left between slices; tests that pass for the wrong reason; fakes and test doubles that behave differently from the code they stand in for. Add to the brief, word for word: "Flag new hand-written tooling that duplicates an established tool, as a finding."
- **Point it at** the never-reviewed PRs from step 1.
- **Grade every finding,** drop false positives (and say how many), and don't fix anything yet.
- **Report:** numbered findings, each with its severity on roost's scale (0 to 4, "Severity" in `roost-config`; a real security finding is severity 0 or 1, one number), `file:line`, the PR and story it came from, whether that code had been reviewed before, and what the session would do.

## 3. Decide each finding

One combined list for every repo, bottom line first ("2 findings at severity 1 in never-reviewed code, 9 at severity 3 or 4"), each finding with its severity and, for each, **fix now**, **ticket for later** (with `bugs.file_all`, **file and leave**), or **skip** (with why, only for a finding that isn't real). Judge security findings the `triage-ticket` way: a real one is severity 0 or 1, one number.

- **With `bugs.file_all` (the default) and `planning.checkpoints: log_and_review` (the default):** the severity decides ("Severity" in `roost-config`): a severity in `bugs.fix_now_severities` is fixed now, the rest are filed and left. Don't ask the user. Log each row in the epic's decisions log (`run-slice`, "Checkpoints: decide, log, review"), with the severity as its reason, so the user reviews it with the rest before release; show the list in the report. A finding whose fix would add or drop an acceptance criterion or a story still stops for the user.
- **With `bugs.file_all` and `planning.checkpoints: each`:** the severity gives each finding's recommendation, and the user decides: show the list with those recommendations and stop for their answers. There's no decisions log; record their answers in the `review-epic:` comment.
- **With `bugs.file_all: false`:** this is the skill's only stop. Wait for the user's decisions.

## 4. Carry the decisions out

- **Fix now:** send each to the owning session, the way `run-bug` sends a fix: test-first, one commit per finding (signed, if `vcs.signed_commits`), on the epic's stack (a new branch on top), with a PR title that follows `vcs.pr_title`. Then the fix's own diff gets a quick `/code-review`, and its PR goes into the epic's Release order comment.
- **File the tickets:** with `bugs.file_all`, a bug for every finding, before its fix is sent, with its severity label ("Severity" in the tracker adapter); with `false`, only the "ticket for later" ones. Each goes under EPIC with Components, a "relates to" link to the story the code came from, and a description that stands on its own. A fix-now bug is named in its fix's message and commit. `close-out-epic` decides later whether a filed-and-left one stays or moves.
- Post one `review-epic:` comment on EPIC with the findings table (each finding's severity, and its ticket named with its summary) and each decision, so the review is on the record.
- **Run on its own,** with `bugs.file_all` and `log_and_review`, nobody else shows the user the decisions you logged, so end with that review: once the fixes are done, show every row you logged, in one table as `build-epic`'s decisions review does, and stop for the user's answers. A row they reverse is carried out (by the session that owns it) before you stop the sessions. Under `build-epic`, its decisions review covers them.

## Report

Open with the status table ("The status table" in `roost-config`): anything the user must do goes in its 🙋 **You** row, which otherwise says **Nothing to do right now.** Then, below it, one line: "PROJ-2306 (Self-serve API keys) reviewed: 14 findings filed, 3 fixed (severity 0 to 2), 9 left (severity 3 or 4), 2 skipped as not real; PRs never reviewed before: 7." Then the findings table with each severity, decision and outcome, each ticket named with its summary.
