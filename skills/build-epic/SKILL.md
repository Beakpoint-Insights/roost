---
name: build-epic
description: Build an epic from its tech lead prompt to release QA, through one Claude session per repo in the team's roost config. Where an epic stands ("where are we on the epic?") is run-slice's status table. Reads the epic's `size:` comment first and asks for one on a new build that has none; a fast-path epic goes straight to one run-slice. Otherwise the lead repo's session plans the build, the user approves the plan and the kickoffs are posted; then it runs run-slice for each story in order, slice-handoff between stories, the epic's "before release" work, review-epic, close-out-epic and release-qa. Starts without asking and keeps going on its own. By default (`planning.checkpoints` set to `log_and_review`) it decides each checkpoint by its recommendation and logs it for one review before release QA, stopping only for the plan, that review, the apply gate, changes to scope or spending, blockers only the user can clear, and close-out. Use when the user says "build PROJ-X", "build the epic", "develop PROJ-X", "start building PROJ-X", "do all the slices", "take this epic to release", or the older "run the epic" and "run the rest of PROJ-X". Run it from a separate orchestrator session, not from inside any of the repos.
---

# Build Epic

You coordinate a whole epic the way `run-slice` coordinates one story. You never edit, build or run tests in any repo yourself. One session per repo in the config's `repos` does the work, through `SendMessage`, exactly as `run-slice` describes. With `planning.sessions: fresh_per_slice` (the default), each slice gets fresh sessions that `run-slice` starts, named for the story, and stops after `slice-handoff` (once the next kickoffs are current, or after the last slice), and planning and the before-release work get sessions of your own (Inputs); with `reuse`, the user's open sessions do every slice. The **lead session** is the session of `planning.lead_repo`.

**First, load the team config with `roost-config`.**

Being asked to build the epic is the go-ahead. Don't ask for another one, at the start or between slices. Tell the user what you started and why, and keep going.

## Inputs

- **EPIC:** the epic's ticket key.
- **The sessions:** with `fresh_per_slice`, you start them the way `run-slice` step 0 starts a slice's sessions (same directory rule, start, check and blocker), and stop only the ones you started:
  - **Each slice:** `run-slice` starts and stops them.
  - **Planning (step 2):** one session in the lead repo, named `<EPIC> <repo.session>` (for example "PROJ-2306 API session"). Its brief is the tech lead prompt, word for word, under the first line "build-epic: plan EPIC as its tech lead". The prompt says what to report; don't add the generic report request. Plan changes and the go-ahead to post the kickoffs go to the same session. Stop it once step 2's check (item 5) passes. On a resume where planning isn't finished and that session is gone, start a fresh one with the same name and send it "resume planning EPIC", with the plan's path and branch from the state file and what's left (the checkpoint, or posting the missing kickoffs). Never send the tech lead prompt again: that starts a second stack.
  - **Before release (step 4):** one session for each repo that has before-release work, named `<EPIC> <repo.session>`, started when that repo's first item is sent. Its brief is that first item's instruction, as step 4 says, with the report request; every later step 4 item for that repo (fixes, `review-epic`, the runbook refresh, `release-qa`) goes to the same session. Stop them once `release-qa` has given its call and no before-release fix is outstanding.

  With `reuse`, a session for each repo the epic touches must be open; if one isn't, that's a blocker: ask the user to open it, and stop.

## Status: "where are we on the epic?"

Invoke the `run-slice` skill (the Skill tool, not a read of its file, so you have all of it) and use its Status for an epic: one row per story in story order, then the step table for the story in progress. Add one line under it: the counts from the epic's **Carry-over** comment ("before release: 2, later: 5"). Every ticket in the reply is named with its summary ("Naming tickets" in `roost-config`), the headings and the closing lines included. Read-only; send nothing.

## 1. Find where the epic is

**The size call, before anything else:** read the epic's `size:` comment (`shape-epic`'s size call) before you find sessions or send anything, and record its budget and path in `EPIC.md`. **Without one, on a new build, stop before sending anything.** A new build is one with no kickoff comments on its stories, no plan (a plan commit on a `gh stack` named for the epic in the lead repo) and no `<team.state_dir>/EPIC.md`. A build that's resumed, or an epic whose stories already have their kickoffs, carries on without a size call: say so in one line, take the full path, and let `run-slice` estimate each slice's budget. On a new build without one: say the epic has no size call, and ask for it, recommending that `shape-epic` makes it (its size call reads the epic and posts the `size:` comment), or that the user gives the five lines (job, smallest change, existing tools, budget in hours, path) for you to post. Don't plan, start a session or send a kickoff until it's there. This is a blocker, not a checkpoint: once the comment is on the epic, start from here again.
- **Fast path:** the `size:` comment's Path line says fast. The story count doesn't decide it: an epic with one story whose size call says full takes the full path. Its one story needs the kickoff comments `shape-epic` wrote. There's nothing to plan: skip planning ("2. Plan the build") and go straight to building the slice ("3. Build each slice"), sending the story to one `run-slice` with the whole budget. Still go through the list below first, for the story's state, your record and the epic's comments. If the kickoffs are missing, that's a blocker: ask the user to finish `shape-epic`'s fast path, and stop.
- **Full path:** the Path line says full, or there's no size call on a resumed build. Carry on below.

**Then, new build or resumed:** work out which roost you run ("Which roost is running" in `roost-config`), and say it in your first report. With `reuse`, then do `run-slice`'s step 0 now: find the sessions and check every one runs the same roost as you, stopping if they don't, and record them in `EPIC.md`; planning (step 2) and the before-release work (step 4) send work without going through `run-slice`, so this check can't wait for it. With `fresh_per_slice` there are no sessions to find yet: each one is checked as it's started (Inputs).

1. **Story order:** the order the epic's build guide or its stories give ("Slice 1", "Slice 2", …); if neither says, the order the stories were created in.
2. **Each story's state:** at `tracker.statuses.ready_for_release` or later is done; otherwise use `run-slice`'s resume check for it.
3. **Your record:** read `<team.state_dir>/EPIC.md` if it exists: the story order, the current story, the session names, and the IDs of the epic's Release order, Carry-over and Decisions comments. Read `<team.state_dir>/<EPIC>-decisions.md` too, if it exists. Check it against the tracker and GitHub the way `run-slice` checks its state file.
4. **The epic's comments:** Release order, Carry-over and **Decisions**. With `log_and_review`, the Decisions comment is the log that travels: if the state file has no ID for it (another machine), find it among the epic's comments and record its ID; if the decisions file is missing or has fewer rows, rebuild it from the comment. Carry on the numbering from the last row. Never start a second Decisions comment or a second log; create one only when the epic has none.
5. **Kickoffs and plan:** whether every story has a kickoff comment for each repo it touches (each titled with that repo's `kickoff_title`), and whether a plan already exists: the plan path and stack in your state file, or a plan commit on a `gh stack` named for the epic in the lead repo.
   - **Every story has its kickoffs:** planning is done; go to step 3.
   - **Some stories have kickoffs and others don't:** posting was interrupted. Ask the lead session to post only the missing ones from the approved plan, then do step 2's check (item 5).
   - **No kickoffs, but a plan exists:** planning stopped before or at approval. Pick up at step 2's checkpoint with that plan; don't send the prompt again, which would start a second stack.
   - **No kickoffs and no plan:** start at step 2.

Tell the user in one short table where the epic is and where you're starting, then start.

## 2. Plan the build

Only when the stories have no kickoff comments yet. The plan is written by the lead session, acting as the epic's tech lead, from the prompt `shape-epic` attached to the epic.

1. **Get the prompt:** the epic's attachment `<EPIC> Tech Lead Prompt.md` (see "Read an attachment" in the tracker adapter). If there isn't one, that's a blocker: tell the user to run `shape-epic`'s handoff phase, and stop.
2. **Send it** to the lead session word for word, with the first line "build-epic: plan EPIC as its tech lead". The prompt itself says to stop for approval after the plan, and what to report. As soon as the reply names the plan's path and stack, record them in the state file, so a restart resumes at the checkpoint instead of planning again.
3. **Checkpoint: the plan.** When the lead session replies, show the user its plan in one message: the plan's path and stack, each story's tasks for each repo in order, the current-state findings, the blockers, the open questions, any contradictions it found, its **Rollout needed** line, and its **Existing tools considered** section. A plan that adds tooling (a CI check, a linter, a scanner, a generator, a script) with no such section, or that writes its own where an established tool does the job, is flagged at the top of the checkpoint, with a recommendation to send the plan back to the lead session to add the section, naming the established tools that already do the job, and to use one of them unless none fits. The lead session names and checks the tools; any you name yourself in the meantime are marked unchecked. Every current-state finding and every contradiction must cite its `file:line`, or a query and its result; send any that doesn't back to the lead session before you show the plan, and never fill the gap from memory. Treat a claim inferred from names or dates (a migration's date as the age of the data, a code comment as the author's intent) as unchecked until it's checked against the data or the user. If the plan says no but it adds a migration, a backfill or a flag, say so and recommend yes. Recommend an answer for each open question. If the user asks for changes, send them to the lead session and show the updated plan; repeat until they approve.
4. **Approve:** tell the lead session the user approved, and to post the kickoff comments and the Release order comment (its prompt's section 5). Wait for its report.
5. **Check:** read every story's comments yourself, not just the report. Every story has its kickoffs, and the epic has a Release order comment. If the rollout is needed, the epic has its deploy ticket with sub-tasks, and the runbook is on the plan's stack. If any are missing, ask the lead session for those only, and check again. Record the plan's path, the stack and the Release order comment's ID in the state file. Then start the first story.

## 3. Build each slice

For each story, in order, from the first that isn't done:

1. Run `run-slice` for it. Its checkpoints (the combined review list in step 3, the exploratory bugs in step 5) follow `planning.checkpoints` ("Checkpoints: decide, log, review" in `run-slice`):
   - **`log_and_review` (the default):** decide each row by `run-slice`'s rule (with `bugs.file_all`, the default, every finding is filed as a bug with its severity, and severities in `bugs.fix_now_severities` are fixed now, without asking: "Severity" in `roost-config`), carry it out and log it in `<team.state_dir>/<EPIC>-decisions.md` and the epic's **Decisions** comment. Don't stop, except for a real stop (a scope change, spending, the apply checkpoint, a blocker only the user can clear), and then only for that row.
   - **`each`:** they're the user's. Collect each checkpoint's decisions in one message; don't split them into several questions.

   Each slice has its time budget, stated at its kickoff. At twice the budget, or when the user says it's taking too long, cut it as `run-slice` says ("Cutting a slice"): ship what meets its acceptance criteria, file the rest, log the cut, and stop only for a criterion the cut would drop.
2. When the slice is done, `run-slice` runs `slice-handoff` for it. With `log_and_review`, its sorting table is decided and logged the same way. With `each`, show the sorting table; it's the only stop between slices.
3. Once the sorting is decided, let `slice-handoff` finish its remaining steps (the Carry-over comment, the epic's tests, the next story's kickoffs, the stacks). Then start the next story straight away, from those updated kickoffs, and log "start the next slice" as a decision. Don't ask whether to.

Between slices, with `fresh_per_slice`, never carry a session on: `run-slice` stops the finished slice's sessions and starts the next story's fresh, each with its kickoff, the Carry-over comment and its branch as its whole brief. With `reuse`, carry the same sessions on, and say at the top of each kickoff message which story it's for, since the sessions have just worked on another one.

## 4. Before release

Before QA, if `deploy.migrations_run_on_deploy` is false, check the epic's deploy ticket lists every migration on the stacks, with pre-deploy sub-tasks for staging and production (`stacked-prs`). Add whatever is missing.

After the last slice, `slice-handoff` runs with no next slice, so everything it sorts is "before release" or "later". With `fresh_per_slice`, `run-slice` then stops the last slice's sessions, before any of the work below and before `release-qa`.

Manual tests with `When: after release` don't hold up the release call; list them in the final report with the user as their owner.

Person-owned tasks (labelled `tracker.person_task_label`) are never sent to a session. Those whose "When" is before release go in a 🙋 **Your turn** block for their owner, and the release call waits for them; those after release are listed in the final report.

1. Send each "before release" item to the session that owns its code, by kind:
   - **A Bug:** `bug-bash` in that session.
   - **A task or follow-up ticket** (not a Bug): the ticket itself, sent as one instruction (test-first, one commit, pushed on the stack, and the ticket moved to `tracker.statuses.ready_for_release`), with the usual report request.
   - **Unautomated scenarios:** `automate-tests`, for the test they're in, in the session of the repo that holds that test's automation (the e2e repo's, or the repo with the eval cases). Never for a manual test.
   - **A manual test not run yet:** to the session of the repo that owns the work it checks, to run and record as `run-slice` step 2 says.
   - **An item that needs more than one repo:** write each repo's part with `cross-repo-handoff`, then send them in `repos` order. Send a dependent repo's part only when the repo it depends on reports done and the stack is restarted. Writing the parts isn't the fix; each has to be built.

   Wait for every report.
2. Refresh the epic's **Carry-over** comment, as `slice-handoff` step 3 does, so fixed items leave the table.
3. Run `slice-handoff`'s step 4 once more, so every test in the epic passes against the newest branches.
4. Run `review-epic` for EPIC: a whole-epic `/code-review` at high effort in every repo (and `/security-review` in the lead repo), with its own checkpoint. Fixes it asks for go back to step 1, and the tickets it files for later are placed in step 6.
5. **Checkpoint: the decisions review,** with `log_and_review`, before close-out and release QA. Read `<team.state_dir>/<EPIC>-decisions.md` (or, on another machine, the epic's **Decisions** comment) and show the user every row in one message, as one table (#, Story, Question, Options, Picked, Why, Outcome), with any row whose Outcome is still empty marked. Say that any decision they reverse becomes a fix made before release. Stop for their answers; don't start `close-out-epic` or `release-qa` until they've answered. Then write each answer in the row's **Reviewed** column ("kept", or "reversed: <their choice>"), in the file and the comment, and send each reversed row to the session that owns it as a "fix now" item (step 1), or create the ticket or record the skip they chose. A "From this slice?" candidate (from `slice-handoff`'s wide search) that the user confirms gets its "relates to" link to that slice's story, and the epic as its parent and Components if missing, as `slice-handoff` step 2 does; one they don't confirm is left untouched. With `each`, there's no log, and no review here.
6. Run `close-out-epic` for EPIC. Every open ticket gets a place: fixed before release (back to step 1), moved to the epic's follow-up epic, or made standalone, each with a link back and a description that stands on its own. The epic ends with no open tickets except what's being fixed and the deploy ticket.
7. **Refresh the rollout runbook,** if the epic has one. Ask the session of `deploy.runbooks.repo` to run `write-runbook` again on the epic's deploy ticket, against the finished stack: check every command against the code, fill in the literal values, add the migrations and anything else the build changed, and take off the draft mark. The runbook and the deploy ticket's sub-tasks must still match. The new commit goes on top of that repo's stack and into the Release order comment.
8. Ask the e2e repo's session to run `release-qa` for EPIC; when the config has no e2e repo, ask the lead repo's session, and `release-qa` does its no-browser QA. It gives the release call, which also needs every manual test done on a passing run (except after-release ones), every `apply:` recorded with no drift, and every "before release" item done.
9. New bugs from QA are filed with their severity. With `bugs.file_all`, the severities in `bugs.fix_now_severities` go back to step 1 without asking, and are logged as decisions (with `planning.checkpoints: each`, the severity is the recommendation: show them and go back to step 1 with the user's decisions); with `false`, release-blocking ones go back to step 1, with the user's decision first. Anything QA finds that can wait goes through `close-out-epic` again. If a fix changes a migration or a rollout command, refresh the runbook again (step 7).
10. **Checkpoint: the second decisions review,** with `log_and_review`, before you give the user the release call. Show every row added to the decisions log since item 5 (QA's bugs, their fixes, the reviews of those fixes, and anything decided while carrying out reversals), in one short table as item 5 does, and stop for the user's answers. A row they reverse is carried out before release (back to step 1), and the release call waits for it. Leave this out when no row was added after item 5.
11. **Loop until a pass adds nothing.** After any fix from item 9 or 10, re-run the epic's tests those fixes touch (as `slice-handoff` step 4 runs them) and ask the `release-qa` session to re-run the charters that cover the changed code, then go through items 8 to 10 again: new bugs, the second review of any new rows. Repeat until a pass adds no new rows and fixes nothing. Only then give the user the release call, from that last pass.

Shipping (merging the stacks in Release order and deploying) isn't part of this skill. A repo with `apply_gate` is different: its plans are applied slice by slice through `run-slice`'s apply checkpoint, so before the release call, check every one of its PRs has its `apply:` comment and a fresh plan shows no changes ("The apply gate" in `roost-config`). Whenever you tell the user a stack is ready to merge, name every PR the merge takes and check each belongs to that deploy (`stacked-prs`, One deploy per stack); if the repos release with a release PR (`deploy.release_tool`, for example Release Please), for the one that follows, run `git fetch origin`, then check `git diff --name-only origin/main origin/<release branch>` shows only the release files. End with the release call, the Release order comment, and the close-out comment saying what was deferred and where it went.

## Keep the state file current

`<team.state_dir>/EPIC.md` holds the config the run uses (its path and `team.name`; on a resume, stop if a different one loaded, as "Orchestrators record their config" in `roost-config` says), the roost the run uses (the line from "Which roost is running" in `roost-config`, checked against every session as `run-slice` step 0 does), the story order, the story in progress, the sessions (with `fresh_per_slice`, each one's id, name and directory, and whether it's stopped), the Release order, Carry-over and Decisions comment IDs, and each story's outcome in one line (PRs, tests, what was carried over). Each story's own detail stays in `<team.state_dir>/STORY.md`, which `run-slice` keeps. Update it after every slice and every decision.

## Progress updates

Use `run-slice`'s progress updates: its watcher and heartbeat, its three formats and its update prompt, word for word, with one log for the epic (`{LOG}` is EPIC, so `<team.state_dir>/EPIC-updates.md`). Each update names the story it's about: `{STORY}` is the story in progress, in the update's heading and its log line, and `{BUDGET}` is that story's budget. During the before-release work (step 4) no story is in progress: `{STORY}` is the item being worked on and `{BUDGET}` is left empty, so the prompt cuts nothing. The watcher watches the sessions, branches and PRs you sent work to for the story in progress, or for the before-release work.

## Report to the user

Lead with where the epic is ("PROJ-2306 (Self-serve API keys): slices 1 to 3 done, PROJ-2789 (API keys page) frontend running"), then a 🙋 **Your turn** block if there's anything to do, then the epic Status table.

Every ticket in a report is named with its summary ("Naming tickets" in `roost-config`). At the end: the release call, every PR in Release order with its checks, the tests and their status, the person-owned tasks and manual tests (`When: after release`) still to do after release (with their owners), and what was deferred, taken from the epic's **Close-out** comment (`close-out-epic` clears the Carry-over comment).
