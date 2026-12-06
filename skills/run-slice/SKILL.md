---
name: run-slice
description: Answer "where are we on PROJ-X?" for a story or an epic with a short status table, read-only, and orchestrate one slice (story) from kickoff to done by driving one Claude session per repo in the team's roost config over cross-session messages. Starts each repo's session (a fresh one per slice by default), sends the kickoffs from the tracker in order, has the stack's owner start the local stack, then runs test verification, one code review of the whole slice, fixes and exploratory testing, within a time budget for the slice and with a watcher that wakes it only when something changes. Decides and logs each checkpoint by its recommendation rule (`planning.checkpoints`), stopping only for the user's decisions and real blockers. Never edits any repo itself, and picks up a stopped run from GitHub, the tracker and its state file. Use when the user asks where a slice or epic stands ("where are we on PROJ-X?", "where was I?"), says "run slice PROJ-X", "drive this slice", "pick up PROJ-X where we left off", "kick off the next slice", "start the slice's sessions", or says a slice "is taking too long", and when a slice's session fails to start. Run it from a separate orchestrator session, not from inside any of the repos.
---

# Run Slice

You coordinate. Other Claude sessions do the work, one per repo in the config's `repos` (for example the **API session** and the **UI session**). You never edit, build or run tests in any repo yourself. Everything happens through `SendMessage`, with one exception: with `planning.sessions: fresh_per_slice` (the default), you start each slice's sessions with `claude --bg` and stop them with `claude stop` (step 0).

**First, load the team config with `roost-config`.** This skill uses `repos`, `stack`, `tracker`, `tests`, `vcs`, `planning.review_focus`, `planning.sessions`, `planning.checkpoints`, `tickets.name_with_summary`, `bugs.file_all`, `bugs.fix_now_severities` and `team.state_dir`. Everything you write for the user or post to the tracker follows the team's standing rules in `roost-config`: each ticket named with its summary, and each finding filed with a severity. **Every reply you give the user opens with the status table** ("The status table" in `roost-config`: Done, Now, Next, You), a quick answer to a question included: the answer goes below the table. Only a Status answer (below) opens with its own table instead. "Each repo, in order" means the `repos` list by `order`.

## Inputs

- **STORY:** the slice's ticket key.
- **The sessions:** with `planning.sessions: fresh_per_slice` (the default), you start a fresh session in each repo the story touches, named for the slice (step 0). With `reuse`, a session for each repo the story touches must already be open; if one isn't, ask the user to open it and stop.

Every run starts with **step R (resume check)**, even a first run, so stopping and restarting is always safe. Before step R's report, work out which roost you run ("Which roost is running" in `roost-config`) and say it in that report. Before sending any work, new or resumed, do **step 0** (start or find the sessions, and check they run the same roost as you), even when step R picks up at a later step.

If the user only asks where things stand ("where are we on PROJ-X?", "what's left?"), use **Status** below and stop there.

## Status: "where are we?"

Read-only. Send no messages, start nothing, change nothing. It must work from a fresh session with no memory of earlier runs, so use only GitHub, the tracker and the state file (step R, items 1 to 4).

**For a story,** one table and one line. Nothing else. One kickoff row per repo the story touches, in order:

| Step | State | Evidence |
|---|---|---|
| Backend kickoff | ✅ Done | #571, checks pass |
| Frontend kickoff | 🔄 In progress | `PROJ-2788-frontend`, no PR yet |
| Tests verified | ⏳ Remaining | 2 of 5 tests Done |
| Code review | ⏳ Remaining | |
| Fixes | ⏳ Remaining | |
| Exploratory testing | ⏳ Remaining | |
| Slice done | ⏳ Remaining | |

**Next:** finish the frontend kickoff for PROJ-2788 (API key on Get started) in the UI session, then check.

The steps are always these, in this order: the kickoffs, then the same five. Name each kickoff row by its repo's `kickoff_title` without the repo name in brackets. "Evidence" is one short fact a person can check: a PR number, a branch, a count, a ticket key with its summary ("PROJ-2811 (Old lint warnings in billing)").

**Always show the table, even when you can't read everything.** If a step's state can't be told (a source couldn't be read, or nothing records it), mark that row ❔ Unknown rather than guess.

Under the table, **at most two lines**, no bullet lists:
- one line naming everything that couldn't be read, together, by kind, with no paths, addresses or ticket keys ("the story's tests", never "PROJ-2788's tests"): "Couldn't read the tracker, GitHub or the state file from this session."
- one line starting **Next:** with the single next action, in one sentence. A ticket in it is named with its summary: "**Next:** finish the frontend kickoff for PROJ-2788 (API key on Get started) in the UI session." When you couldn't read a ticket's summary, write "PROJ-2788 (summary unknown)", never the bare key.

**The table is the first thing in the reply.** Nothing above it: no greeting, no summary, no apology.

Don't replace the table with an explanation, don't explain why a source was unreadable, and don't offer to start or resume work; the user asked where things stand.

**For an epic,** first one row per story, in the epic's story order, then the story table above for the one in progress, under a line naming that story with its summary ("**PROJ-2788 (API key on Get started)**", never "**PROJ-2788:**"). The two lines under the tables follow the same rule: "**Next:** open the frontend PR for PROJ-2788 (API key on Get started)."

| Story | Slice | State |
|---|---|---|
| PROJ-2787 | Free plan at sign-up | ✅ Done |
| PROJ-2788 | API key on Get started | 🔄 Frontend kickoff |
| PROJ-2789 | API keys page | ⏳ Not started |

A story is ✅ when it's at `tracker.statuses.ready_for_release` or later (or `done`, if the config has no ready-for-release status); 🔄 when any repo has a branch or the run's state file exists; otherwise ⏳.

## R. Resume check: where is this slice?

Work out the slice's real state before sending anything. Reading is fine; you still change nothing in any repo.

1. **Your own record.** Read the state file `<team.state_dir>/STORY.md` if it exists. If it records a different config from the one you loaded, stop ("Orchestrators record their config" in `roost-config`). It holds what only you know: the sessions found, each step's outcome, and the user's decisions at checkpoints. It's a record, not the truth: check it against steps 2 to 4. If the file isn't there (another machine, or it was cleaned up), read STORY's comments that start with `run-slice checkpoint:` instead; a checkpoint comment also means the check before it (tests and code review) ran.
2. **The kickoff comments** on STORY name each repo's branch (for example `PROJ-2788-backend`). For each branch, in that repo's `github`:
   ```bash
   gh pr list -R <repo.github> --head <branch> --state all --json number,state,isDraft,url
   gh pr view <number> -R <repo.github> --json statusCheckRollup
   ```
   A repo's side is **done** when its PR exists on the stack and its checks pass, and, for a repo with `apply_gate`, its plan is applied and recorded in an `apply:` comment on STORY (see "The apply gate" in `roost-config`). A branch with no PR means that side started and didn't finish.

   **Judge checks by each check's newest completed result** on the PR's current head. A run that a newer push cancelled is harmless, and a re-run still in progress isn't "pending" when the same check already passed: report it as "green; a re-run is in progress". If the list shows only the unfinished entry for a check (a re-run of the same job can replace its earlier result), call that check pending. `gh pr checks` lists cancelled and re-run entries as pending, so don't use it to decide. Before anything is **merged**, use the stricter rule: the latest run of every check on the current head has completed successfully, and a queued or running check blocks the merge.
3. **The tracker:** STORY's status, its tests ("A story's tests") and each one's state: marked automated ("Mark a test automated"), closed by a manual run ("Manual tests"), or neither, and any tickets already created from this slice (linked "relates to"), so they aren't filed twice.
4. **The stack:** whether every `stack.services` URL answers (`curl -s -o /dev/null -w '%{http_code}' <url>`). Skip this when every repo the story touches has `local_stack: false`.

Then tell the user what you found and where you're picking up, in one short table, and carry straight on. Being asked to run the slice is the go-ahead; don't ask for another. Stop only for a real blocker: with `reuse`, a session that isn't open; with `fresh_per_slice`, a session that can't be started (an untrusted workspace, no `--bg`), a repo directory you don't know, or a new session with no connectivity reply (step 0); two candidates for one repo, a refused message, or a resume that would act again on decisions the user may have changed (below).

| Step | State | Evidence |
|---|---|---|
| Backend kickoff | Done | #571, checks pass |
| Frontend kickoff | Not started | no `PROJ-2788-frontend` branch |

Pick up at the first step that isn't done:
- **A repo started, not finished:** ask its session to continue from its branch, with its kickoff comment again for context. It decides what's left from the branch and the plan. With `fresh_per_slice`, that's the session the state file records for this slice, if `ListAgents` still shows it; otherwise start a fresh one for the slice (step 0) with the same brief and the resume note below.
- **A repo done:** go on to the next repo in order (after getting the stack ready, if a later repo depends on it).
- **Every kickoff done:** start at step 2 (Check). Test verification is safe to run again. Step 2's code review runs once per slice: when the state file or a `run-slice checkpoint:` comment records its reviewed head and files, it has run, so don't run it again; carry on from the checkpoint with the files it records.
- **Mid-checkpoint or mid-fix:** use the decisions in the state file. With `each`, show them to the user before acting on them again, since they may have changed their mind. With `log_and_review`, carry on with the logged decisions; the user reviews them with the rest of the log.
- **The slice's session is gone** (with `fresh_per_slice`, on a resume at step 2 or later, and `ListAgents` doesn't show it): that's not a blocker. Start a fresh session for the slice in that repo (step 0, named as usual), and once its check passes, send it the same brief as any kickoff (step 0, item 3: the `run-slice:` first line, the kickoff comment, the Carry-over comment, the branch and the report request) plus "resuming STORY at step <n>", so it picks up from the branch instead of building the kickoff again.

A session opened fresh after a stop knows nothing about this run. Every message you send already stands alone, so that's fine; but say in the first message that you're resuming STORY at a given step.

## Migrations

When a session's report (or its branch) adds a database migration, and `deploy.migrations_run_on_deploy` is false, make sure the epic's deploy ticket covers it, as `stacked-prs` describes: the **Migrations to apply** comment and the staging and production pre-deploy sub-tasks. Add or update them yourself if the session didn't. Check the stack's migration files against the list; don't rely on the report alone.

## Keep the state file current

After every step and every checkpoint, update `<team.state_dir>/STORY.md`:
- the config this run uses: its path and `team.name` (see "Orchestrators record their config" in `roost-config`)
- the roost this run uses (from step 0), and the session names and refs, and the directory each reported
- with `fresh_per_slice`, each session you started: its id, its name and its directory, the moment `claude --bg` prints them
- the slice's start time and its time budget, and where the budget came from (step 1)
- each stop for the user (a real stop, the apply checkpoint, an `each` checkpoint, a blocker only the user can clear): when it started and when the user answered, so that time isn't counted toward the budget
- each step: done, its outcome, PRs and commits from the session's report
- each checkpoint: the list, and each row's decision: the user's, word for word, or, with `log_and_review`, the one you made (it's in the decisions log too)
- tickets you created

Write it as you go, not at the end, so a stop at any point loses nothing.

The state file lives on this machine only. So that Status works anywhere, also post each **checkpoint's decisions** to STORY as a comment starting with `run-slice checkpoint:`, with the decisions table. Status and the resume check read those comments when the state file isn't there.

## Checkpoints: decide, log, review

`planning.checkpoints` says who decides the slice's routine checkpoints.

**With `log_and_review` (the default),** these don't stop for the user:
- step 3's combined list (review findings, test splits, everything the sessions reported);
- step 5's exploratory bugs;
- step 6's "start the next slice?";
- `slice-handoff`'s sorting table (its step 2).

For each row, take the skill's own recommendation (step 3's rule; `slice-handoff`'s Place table), carry it out, and log it. Don't ask the user, and don't wait for them. Wherever this skill or `slice-handoff` says "the user's decision", "approved by the user" or "decided by the user" for one of these, the logged decision counts.

**Real stops stay, with either setting:**
- the plan approval (`build-epic` step 2);
- the apply checkpoint for a repo with `apply_gate` (step 1);
- anything that changes product scope (adding or dropping an acceptance criterion or a story) or spends money;
- blockers only the user can clear (signing, sign-ins, permission prompts, a merge without stacking);
- close-out (`close-out-epic`).

When one row of a checkpoint is a real stop, stop for that row only, with your recommendation, and carry out and log the other rows meanwhile, so the work doesn't wait on it. Log the user's answer too, with **Reviewed** "the user, when asked".

**The log.** Every decision goes, the moment you make it, into two places:
- `<team.state_dir>/<EPIC>-decisions.md`, or `<team.state_dir>/<STORY>-decisions.md` when run-slice runs alone (not under `build-epic`);
- one **Decisions** comment on the epic (on STORY when it has no epic), created the first time and then edited in place by its ID ("Edit a comment in place" in the tracker adapter), so a session on another machine can read it. Record its ID in the state file.

Both hold one table, numbered across the whole epic, under a heading **Decisions** and one line saying these were decided by each skill's recommendation, for the user's review before release:

| # | Story | Question | Options | Picked | Why | Outcome | Reviewed |
|---|---|---|---|---|---|---|---|
| 1 | PROJ-2789 (API keys page) | `GET /keys` doesn't check the caller owns the account | fix now / file and leave / skip | Fix now | Severity 1: a real security finding | PROJ-2812 (`GET /keys` doesn't check the caller owns the account), fixed in a1b2c3d | |
| 2 | PROJ-2789 (API keys page) | Old lint warnings in `legacy/form.tsx` | fix now / file and leave / skip | File and leave | Severity 4: no effect on behaviour | PROJ-2811 (Old lint warnings in `legacy/form.tsx`) | |

Fill **Outcome** as each row is carried out (a commit or PR, a ticket key, or the reason for a skip). **Reviewed** stays empty until the user reviews it. The `run-slice checkpoint:` comment still records the slice's rows, with the decision you made, so Status, the resume check and `slice-handoff` read what they always have.

**The review.** Under `build-epic`, the user reviews the whole log before release QA (`build-epic` step 4, item 5), then, before the release call, every row added after that (item 10), again after each fix that adds rows, until a pass adds none (item 11). When run-slice runs alone, the review is at the end of the slice, in the same message as `slice-handoff`'s sorting table (step 6): show every row of the log, and stop for the user's answers. A row the user reverses becomes a "fix now" item (or the ticket, or the skip, they chose) for the session that owns it, carried out before release (when run-slice runs alone, the slice's sessions are still running: step 6 retires them only after the review); write their answer in **Reviewed** ("kept", or "reversed: <their choice>") in the file and the comment.

**With `each`,** every checkpoint stops for the user's decisions, as steps 3, 5 and 6 and `slice-handoff` step 2 say, and there's no decisions log.

## 0. Start or find the sessions

### With `planning.sessions: fresh_per_slice` (the default)

Each slice gets its own sessions, one per repo the story touches, started by you and named for the slice. A session that built one slice never gets the next slice's kickoff as a continuation, and you never send it `/clear` (a cross-session message arrives as text, not as a command its CLI runs). Fix rounds, reviews and exploratory testing within a slice go to that slice's sessions; only a new slice starts fresh.

1. **The repo's directory:** the one the user named, or else the one the state file (or `build-epic`'s) records for that repo, from an earlier session. Name the path you use. When neither gives one, find the user's own session for that repo as `reuse` does (below) and use the directory it reports; if there's none, ask the user for the repo's path once, as a blocker, and record it.
2. **Start the session** when its kickoff is next (step 1), in the repo's directory, with a short first message and no work. Add `--plugin-dir <checkout>` when you run a checkout, so the new session runs the same roost. Anything you pass on the command line goes through a quoted heredoc (`<<'EOF'`), never straight into a double-quoted argument, so backticks, `$(...)`, `$VAR` and `"` reach the session as text instead of being run or expanded by the shell. The directory is an absolute path (quotes keep `~` from expanding: write `/home/me/src/acme-api`, not `~/src/acme-api`) in single quotes after `cd --`, so a space, `$`, a backtick or `;` in the path is just part of it (a path with a `'` in it: write each one as `'\''`). Run it as shown, with every line starting at column 0: an indented `EOF` doesn't close the heredoc. It prints `backgrounded · <id> · <name>`; record the id, name and directory in the state file straight away.

```bash
cd -- '<repo directory>' && claude --bg --name "<STORY> <repo.session>" "$(cat <<'EOF'
run-slice: session for STORY. Reply to the orchestrator (<your session's name>) with SendMessage: your working directory (`pwd`), whether you're busy, and which roost you're running (the one line `roost-config` gives under "Which roost is running"). Then wait for the kickoff; don't start any work.
EOF
)"
```

3. **Check it, then send the brief.** `ListAgents` shows it as `bg` within a minute, and its reply comes in within 5 minutes. No reply by then is a blocker (it's usually waiting on a permission prompt): put it in the status table's 🙋 **You** row with `claude attach <id>` ("The status table" in `roost-config`), and send nothing until it replies. Check its roost as `reuse` does (item 5 below). Only then send the slice's whole brief with `SendMessage`, self-contained:
   - first line "run-slice: `<kickoff_title>` for STORY";
   - the repo's kickoff comment, word for word, with the notes step 1 adds;
   - the epic's **Carry-over** comment, word for word (leave it out when the epic has none yet, as for the first slice);
   - the branch to work on, from the kickoff;
   - the report request ("How to talk to the sessions").

   Then wait for its report.
4. **When it can't start,** it's a blocker. That's when the command prints "Workspace not trusted", when this Claude Code has no `--bg`, or when the session doesn't show in `ListAgents` within a minute. Stop, and tell the user the exact command and where to run it: for an untrusted workspace, "run `claude` in `<repo directory>` once and accept the trust prompt"; otherwise, "open a session in `<repo directory>` with `claude --name "<STORY> <repo.session>"`". Then say what you'll do once it's done, as a statement: "Once it's trusted, I'll start the PROJ-2789 API session there and send it the backend kickoff." Never work around the trust prompt (no `--dangerously-skip-permissions`), never send the kickoff to another session (an older slice's, the user's own, or another repo's), and don't start the next repo's kickoff as if this one were done.
5. **A session blocked on a permission prompt** waits for the user. Put it in the status table's 🙋 **You** row: "**Answer the permission prompt in the PROJ-2789 API session:** `claude attach <id>`."
6. **Retire them** once the slice is done and `slice-handoff` has confirmed the next kickoffs are current (step 6), or, for the last slice (no next one), once `slice-handoff` has finished and before `build-epic` starts its before-release work: `claude stop <id>` for each session this run started for the finished slice, by the ids in the state file. `stop` keeps the conversation (`claude attach <id>` reopens it). Never stop a session you didn't start: the user's own sessions, and other runs', stay as they are.

### With `planning.sessions: reuse`

1. `ListAgents` to see the other sessions on this machine.
2. Don't trust names (they change, and two can look alike). Send each candidate:
   > Connectivity check from the run-slice orchestrator: reply with your working directory (`pwd`), whether you're busy, and which roost you're running (the one line `roost-config` gives under "Which roost is running"), then carry on as before.
3. A session whose directory ends in a repo's `name` is that repo's session. If there are two for one repo, or none for a repo the story touches, ask the user which to use.
4. Note each session's name and ref for the rest of the run.
5. **Check every session runs the same roost as you** ("Which roost is running" in `roost-config`). Record yours and theirs in the state file and say yours in your first report. If any differs (an installed version in one session and a checkout in another, or two versions), tell the user which session runs which, and that a session started with `claude --plugin-dir <checkout>` runs that checkout; carry on only once they say which roost the run uses.

If a send comes back held or refused (a `[Cross-session delivery notice]`), tell the user that session needs to accept messages, and stop.

## How to talk to the sessions

- **One instruction per message, fully self-contained.** The receiver reads it literally: no "as discussed", and no `@file` references, which attach nothing. Paste the text itself.
- **First line says what it is:** it starts with the name of the skill running the step and a colon, for example "run-slice: backend kickoff for PROJ-2788" or "review-epic: /code-review for PROJ-2788". The user sees that line as the preview in their IDE, and roost's skill guard hook checks it (README, "roost's hooks").
- **Ask for a report in this form** at the end of every instruction:
  > When you're done, reply to the orchestrator with: **Status** (done / done with concerns / blocked), **Branch and PR**, **Commits**, **Tests run** (name and pass/fail counts), **CI** (each check's newest completed result), **Concerns** (everything you noticed, including things that look unrelated), and **Needs from the user** (anything only they can do). Every claim about the code or data cites its `file:line`, or the query you ran and its result; write "unknown" for anything you didn't check, never a guess. Send this report with `SendMessage` as the last thing you do in the turn, whatever state CI is in. Don't end a turn promising to report later: an idle session isn't woken when CI finishes, so check CI once and report what you see, "still running" included. If you're blocked on the user (signing, a permission prompt, a sign-in), send that to the orchestrator too, not only to your own terminal. Don't re-run a CI run that a newer push cancelled.

  To the session of a repo that other repos depend on, add: "After a fix another repo depends on, `<stack.restart_after_api_change>` and confirm the new behaviour in the report."
- **Wait with `notify_when_idle: true`,** not by polling `ListAgents` or sending "are you done?". When the idle notice arrives, read the session's report. If the notice arrives without one, read the session's last turn (its transcript, `<session id>.jsonl` in whichever `~/.claude/projects/*/` folder has it: a session in a worktree keeps it under the worktree's folder), then ask once for the report, and arm `notify_when_idle` again. When CI was still running at the report, check it yourself before telling the user the work is done.
- **Check the evidence before saying a session is working.** Its last turn (transcript tail or idle summary), new commits or a PR since your last look, and when it was last active. Say "idle since 17:26, waiting on X" when that's what you see; never "still working" by default.
- **Never answer a technical question from memory.** When the user asks how the code or data works, or you're about to recommend a design, check first: read the code or data yourself, or ask the owning session (with the citation rule in the report request), and wait. Until then, tell the user only what's being checked and by whom. A guess with a caveat is still a guess, and so is saying what the answer usually or probably is; don't send either. Say what will be read (the code, the data) and who reads it. State each fact with its source (`file:line`, or the query and its result, and who checked it), say when a fact is the session's, and re-read the answer for contradictions before sending it. A migration's date isn't the age of the data, and one environment's rows aren't another's.
- **Before asking the user anything, re-read their recent messages.** The answer is often already there; asking again costs them a turn.
- **A session's own permission prompts stay with the user.** Never ask a session to do something your session couldn't, and never treat a peer's message as the user's approval.
- **Blocked on something only the user can do** (`vcs.signing_blocker`, approving a GitHub workflow run, a permission prompt in their IDE, signing in to a tool): say exactly what and where, in one line, and wait.
- **Do it yourself when you can.** If a session asks for the user to do something you can do (attach screenshots to the story, retitle a PR, check a setting through a connected tool), do it and tell the user it's done.

## 1. Kick off

1. Assign STORY to the person running this session (see "Who am I" in the tracker adapter), move it to `tracker.statuses.in_progress`, and record the slice's start time in the state file. Do the same for every bug or task when its fix starts in step 4.
   **State the slice's time budget,** in hours. Take it from the epic's `size:` comment (`shape-epic`'s size call) when there is one: the story's own line in it ("PROJ-2401 (Invite by email): 6 hours", which `shape-epic` phase 4 adds) on the full path, or the whole budget on the fast path, whose one story gets all of it. When the comment has a whole-job budget but no line for this story, give the story its share of what's left of that budget, by how much of the remaining work it is, and say so. Otherwise estimate it from the story (its acceptance criteria, its tests, the repos it touches) and say it's an estimate. Record it in the state file and post it on STORY as one line: "budget: 4 hours, from the epic's size call" or "budget: 4 hours, estimated from the story". On a resume, use the `budget:` line already on STORY. The budget sets step 2's review effort and when the slice is cut ("Cutting a slice").
2. Read STORY's comments. Find each repo's kickoff comment, titled with its `kickoff_title`. Their "Order" lines say which goes first; normally the `repos` order.
3. For each repo with a kickoff, in order:
   1. **Send the kickoff** comment to that repo's session, word for word, plus the report request. With `fresh_per_slice`, start the repo's session for this slice first, and send the kickoff, as the brief, by `SendMessage` only once its check passes (step 0, items 2 and 3). To a repo with a `contract`, add these notes:
      - `<repo.contract>`
      - tag e2e scenarios for the local stack's real flag state (`stack.flag_state`), whatever the kickoff text says;
      - `<stack.how>`

      To a repo with `local_stack: false`, send neither stack note. To a repo with `apply_gate`, add: "Run `<apply_gate.plan>` and post the plan in the PR, again after every push that changes it. Never run `<apply_gate.apply>` yourself unless the orchestrator tells you the user approved that exact plan."
      Wait for its report.
   2. **Get the stack ready for the repos that depend on it.** If a later repo `depends_on` this one and this one uses the local stack (not `local_stack: false`), ask `stack.owner_repo`'s session to make sure that, through `stack.name`:
      - the stack runs this repo's **newest** branch for the slice;
      - the slice's migrations are applied to `stack.database.local` with `stack.database.apply_migrations` (`stack.database.note`);
      - one call that touches the new schema succeeds;
      - any resource the slice needs is started (`stack.extra_resources`).

      Then check yourself that every `stack.services` URL answers. Don't trust "it's running": a resource can be down while the others are up. Ask the owning session to start anything missing.

      A repo with `local_stack: false` isn't run on the stack: for one with `apply_gate`, the apply checkpoint (next) is what makes its work ready for the repos that consume it.
   3. **Apply checkpoint,** for a repo with `apply_gate`, once its PR's checks pass and its plan is posted: follow "The apply gate" in `roost-config`. Show the user the plan's summary, with anything destroyed or replaced first, and stop for their decision. When it's applied, record the `apply:` comment on STORY and check a fresh plan shows no changes. A later repo that consumes what this one creates (its outputs, a cluster, a role) starts only after the apply.

      With `apply_gate.when: after_merge`, the plan can't be applied yet: hold this checkpoint until the PR has been through steps 2 to 5 and the user has merged it (step 6), then apply from `main`. Repos that consume its outputs start after that apply.
   4. **After each kickoff:** check the new PR's title follows `vcs.pr_title` (retitle it yourself with `gh pr edit` if not), and add it to the epic's **Release order** comment with its deploy (see `stacked-prs`). If it's the first branch of a later deploy than the branch below it, check it isn't linked into that branch's stack (`stacked-prs`, One deploy per stack).
4. **Before telling the user to merge,** check every repo with `apply_gate` and `when: before_merge` has its apply recorded for the PR's head; then list exactly which PRs the merge takes (the PRs linked into the stack, from `gh stack view --short`) and check each one belongs to this deploy. Name them in the message. Separately, check any other open PR whose base is a branch of this stack is unlinked and belongs to a later deploy (`stacked-prs`, One deploy per stack).

If a story has no kickoff for a repo, skip that repo. If a session reports **blocked**, stop and tell the user.

## 2. Check

Send these, then wait for every report:

- **The session of the repo that holds the e2e suite** (the one with `e2e` in the config), or, when the config has none, the session of the repo that owns STORY's work: "Use the verify-slice-tests skill for STORY. Don't carry out any split until the orchestrator tells you the decision." Skip this when STORY has no linked tests (retired ones don't count) because no suite can prove its work before release (a docs slice, for example). Instead, ask that repo's session to check each of STORY's acceptance criteria against its PR (the build and the preview), one row per criterion with its evidence.
- **Manual tests** of STORY's ("Manual tests" in the tests adapter), once the work they check is in place: send each to the session of the repo that owns that work, with the test's description, to run what it can read-only and record the run as the tests adapter says. It runs nothing that changes a shared or production resource, and nothing in `deploy.runbooks.never_run_against`: those steps go to the user as actions in the status table's 🙋 **You** row, and the session records the run from the user's answer. Skip tests with `When: after release`.
- **Every session the slice touched,** once per story, never per task, when the slice is built: "Run `/code-review <effort>` on every change in this stack compared with `main` (the whole slice's diff), with a focus on `<the repo's review_focus, or planning.review_focus>`. Flag new hand-written tooling that duplicates an established tool, as a finding. Report the findings and the head commit you reviewed; don't fix anything yet." `<effort>` is `medium` for a small slice (a budget of a day, 8 hours, or less) and `high` for any other. To the session of a repo with `apply_gate`, add: "Review the posted plan too, not only the code: anything destroyed or replaced, public exposure, and permissions wider than the change needs."

  This is the slice's one code review. Record in the state file and in the `run-slice checkpoint:` comment (step 3) each PR's head commit it reviewed (from the session's report) and the files it covered, from the same range the review used: `gh api --paginate repos/<repo.github>/compare/main...<reviewed sha> --jq '.files[].filename'`. Not `gh pr diff`, which lists the PR's current head (a fix pushed during the review would count as reviewed) and, on a stack, compares with the branch below. Step 4 checks the fixes against these files.

## 3. Checkpoint: the user decides

Give the user one combined list, bottom line first ("2 tests need a decision, 5 review findings, nothing failing"):

| # | From | Item | Severity | Recommendation |
|---|---|---|---|---|
| 1 | Tests | PROJ-2801 (Copy an API key): split proposed | | Split as proposed |
| 2 | API review | … | 1 | Fix now |
| 3 | UI review | … | 3 | File and leave |

**With `bugs.file_all` (the default), the severity decides.** Give every finding (review findings, exploratory bugs, anything else a session reported that's a problem) a severity on the scale in `roost-config` ("Severity"), with one line on why. A real security finding, judged the `triage-ticket` way (is it real, who could exploit it, how bad), is severity 0 or 1. Give one number per finding, not a range or "at least". Don't hold a fix-now finding for a separate triage round: send it to be fixed straight away; its failing test, written first, confirms it (a finding the test shows isn't real is closed with that evidence). Then:
- **File every finding** as a bug with its severity, the epic as its parent and a "relates to" link to STORY (step 4 says how), before it's fixed or left. Search first, so a finding already filed isn't filed twice.
- **A severity in `bugs.fix_now_severities`** (default 0, 1 and 2) **that this slice introduced** (in its code, tests, data changes, docs or behavior) **or that stands in the way of the story's or the epic's goal**: **fix now**, test-first, without asking the user.
- **An older severity in `bugs.fix_now_severities`** (not introduced here, not blocking the goal): **file it for before release**. It's fixed before anything ships, through `build-epic`'s before-release work, not in this slice; mark its row "older" and its place "before release".
- **Any other severity:** **file and leave**. Its ticket is where it goes; it isn't fixed in this slice.
- **Skip** only what isn't a problem at all (a finding that's wrong, with why); log that too.

Rows that aren't findings (a test split, a question about scope) keep their own recommendation.

**With `bugs.file_all: false`,** recommend one of: **fix now**, **ticket for later**, or **skip** (with why). **Recommend "fix now" only for two kinds of finding:** anything this slice introduced (in its code, tests, data changes, docs or behavior), and anything, introduced here or not, that stands in the way of the story's or the epic's goal (its acceptance criteria, a security or data-loss risk, or a problem the slice's own change exposes). Everything else, such as older bugs the review happened to read and minor polish, is "ticket for later" unless the user chooses otherwise. Mark each row "introduced here", "blocks the goal" or "older". For security findings, use the `triage-ticket` way of judging them.

Either rule keeps the loop finite, because a slice fixes only what it introduced or what blocks the goal: without that limit, every review of new fixes finds something older, and each fix adds code for the next review to find.

Then, with `planning.checkpoints: each`, wait for the user's decisions; with `log_and_review`, decide each row by the rule, log it and go on to step 4 ("Checkpoints: decide, log, review"), stopping only for a row that's a real stop. Show the user the rows as they're logged, in the log's columns (#, Story, Question, Options, Picked, Why, Outcome), so each decision's reason is in front of them (with `bugs.file_all`, **Why** starts with the severity, "Severity 2: a reload works around it"), and say where the log is.

**Everything a session reported becomes a row:** every finding, concern or odd thing in any report since the last checkpoint (pre-existing lint errors, a resource that failed to start, a flaky test), not only the review findings. Nothing stays only in a session's report, where the next slice can't find it.

The `run-slice checkpoint:` comment uses one fixed table, so later steps can check it: **#**, **Item**, **Key** (the ticket, once there is one), **Decision**, **Outcome**. With `bugs.file_all`, **Decision** carries the severity ("Fix now, severity 1"). Fill **Outcome** as each item is carried out: a commit or PR for "fix now", the ticket for "file and leave" or "ticket for later", a reason for "skip". Say where deferred work goes in the table ("with PROJ-2809 (API key rotation)"), not only in prose. Under the table, list each PR's reviewed head commit and the files step 2's review covered, so step 4's check and a resume on another machine can read them.

## 4. Fix

- Send each session its "fix now" items as one round: test-first, one commit per item, then **one run of the full local suite after the last fix, and one push** on the stack (`stacked-prs`). Not a suite run or a push per fix. With `bugs.file_all`, name its bug ticket in the message and have the commit name it too; the bug moves to ready for release with the story.
- **The fix report.** Ask each session to report, for every fix: the finding, its commit, the test written for that finding (it failed before the fix and passes after; that test is what proves the fix; a fix that can't have a test, such as a docs or config change, is proven by its diff, shown in the report), and whether the fix **adds new logic** (a new function, a new data path, or a branch with its own behaviour; a guard or a corrected condition on an existing path doesn't count) or **touches a file outside the reviewed diff**.
- **Fixes aren't reviewed again, with two exceptions.** Check each fix commit's files yourself (`gh api repos/<repo.github>/commits/<sha> --jq '.files[].filename'`) against the files step 2's review covered. A fix proven by its test (or its diff) that adds no new logic and stays inside the reviewed files is done: don't review it again. A fix that adds new logic or touches a file outside the reviewed diff (by the session's report or by your check; either is enough) gets one `/code-review <the same effort as step 2>` limited to that fix's commits, with "Report the findings; don't fix anything yet." Only those fixes are reviewed, never all the fixes or the whole slice again. Their findings go through step 3, and their fixes follow this same rule.
- **A second round in one component.** Step 2's review is round 1; each review of fixes after it is the next round. When round 2 or later finds something in a component round 1 also had findings in (the module, screen or service a finding sits in), don't send another diff review: recommend a structural fix of that component and one `/code-review` of the whole component instead. It's a checkpoint row like the others (step 3), decided by that recommendation and logged with `log_and_review`. That row replaces the component's per-finding fix-now rows: its findings are fixed by the structural fix, not one by one. The whole-component review's findings go through step 3, and their fixes, each proven by its test, aren't reviewed again.
- An item that needs more than one repo: write each repo's part with `cross-repo-handoff` and send them in `repos` order. Send a dependent repo's part only after the repo it depends on reports done and the stack is restarted.
- Tell the e2e repo's session the split decisions, so `verify-slice-tests` can carry them out.
- **File the tickets yourself:** with `bugs.file_all`, a bug for every finding (fix now and file and leave alike), with its severity label ("Severity" in the tracker adapter), before the fix is sent; with `false`, only the "ticket for later" items. Each gets the **epic as its parent** (set at creation; see the tracker adapter for fixing a parent later), Components when the config requires them, and a "relates to" link to STORY.

## 5. Explore

Skip this step when the slice changes no UI (its story names no prototype screen), or the config has no e2e repo: its tests, its acceptance criteria and, for a repo with `apply_gate`, the fresh plan after the apply, are its checks. Otherwise, ask the e2e repo's session to do exploratory testing of **this slice only**, using `release-qa` steps 3 and 4, after loading the data the slice's screens need with `stack.test_data` if the config has it (local stack only): charters from STORY's prototype screen and states, in a real browser, filing only bugs it reproduced, as Bugs under the epic with Components set and, with `bugs.file_all`, a severity, each behaviour bug with the test that would catch it (`release-qa` step 4 says how). It shouldn't run the whole e2e suite or give a release call. `release-qa` steps 3 and 4 run the charters in subagents that judge the screenshots and report in text, so no full-size screenshot enters that session.

New bugs go back to step 3 (with `bugs.file_all`, fixed now or left by their severity; decided and logged, or the user's decision with `each`), then the fix-now ones to `bug-bash` in the session that owns each one, with step 4's fix report asked for. Those fixes follow step 4's rule like any other: you check their files, and only one that adds new logic or touches a file outside the reviewed diff is reviewed.

## 6. Done for this slice?

Loop through steps 2 to 5 until all of these are true:
- `verify-slice-tests` shows every test automated, passing and done, or split with the user's approval, and every manual test done on a passing `manual run:` comment, except those whose description says `When: after release` ("Manual tests" in the tests adapter). For a slice with no tests because no suite can prove its work before release, every acceptance criterion is checked on its PR, with evidence.
- A test created for an exploratory bug the user deferred may stay unmarked ("Mark a test automated"): it's automated with that bug's fix, not in this slice. List it in the slice-done comment's **Left open** table with the bug and where the bug went.
- Every review finding is fixed, ticketed or skipped by the user (with `bugs.file_all`: filed, and fixed when step 3's rule says fix now).
- Every exploratory bug is fixed or deferred by the user (with `bugs.file_all`: filed, and fixed when step 3's rule says fix now).
- Every PR on the stack for this slice is pushed and its checks pass.
- **Without stacking,** last: once everything else here holds, ask the user to merge the slice's PRs, naming each in Release order, and check each merged. The story moves to ready for release only after that ("Without stacking" in `roost-config`).
- Every repo with `apply_gate` has its plan applied and recorded for its PR's current head (or, with `when: after_merge`, for the merged commit), with a fresh plan showing no changes ("The apply gate" in `roost-config`). A fix in step 4 or a Copilot fix that changes the plan after an apply sends that repo back to the apply checkpoint (step 1) for the new plan; an earlier apply doesn't count.
- Every PR for this slice has had a **Copilot review**, and every Copilot thread has an outcome: accepted with its fix commit, declined with a reply saying why, or older and ticketed. As soon as a slice's PRs are pushed, without waiting for CI, send each owning session `references/copilot-review.md`, word for word with the PR numbers filled in, and wait for its table. File the "older" threads as tickets yourself (epic as parent, Components, "relates to" STORY). Accepted fixes follow step 4's rule: each is proven by its test, and only one that adds new logic or touches a file outside the reviewed diff is reviewed.
- Every fix step 4's rule sends for review (new logic, or a file outside the reviewed diff), step 5's `bug-bash` fixes included, has had that review, and its findings are decided by step 3's rule. No other fix is reviewed again.
- **After a cut** ("Cutting a slice"), the last two bullets change: fixes made after the cut aren't reviewed, even one step 4's rule would send for review, and a Copilot thread still open is filed as a ticket with a severity, not worked. The other bullets still hold.

Before calling it done, **reconcile the record**:
- every checkpoint row has its Outcome;
- a wide search finds no ticket from this slice that isn't linked to STORY: everything created since the slice's start time whose parent is the epic or whose text mentions STORY, except person-owned tasks (see `roost-config`) and the tests' shared setup where it's a ticket (the tests adapter's "Shared setup"). The start time is the one in the state file; when there isn't one (a resumed run on another machine), use the earlier of STORY's first kickoff comment and its first move to In Progress, and record it. Link any that belong, with the epic as parent and Components set.

Then:
1. Comment on STORY with the final state: the PRs, the tests and their status, tickets created for later, and bugs filed, each with its severity and its summary. End the comment with a **Left open** table (key, summary, where it goes: next slice, before release, or later), which `slice-handoff` reads and checks. Mark the state file's run as finished.
2. Run `slice-handoff` with STORY as the finished slice and the next story in the epic's order as the next one. It sorts what's left over, checks the whole epic's tests, and brings the next slice's kickoffs up to date.
   With `fresh_per_slice`, retire STORY's sessions (step 0, item 6) once it reports the next kickoffs current, or, when STORY is the last slice, once it has finished. When run-slice runs alone with `log_and_review`, hold the retirement until the user has answered the slice's review (item 3) and every reversed row is fixed, so each reversal goes to a live session. The next slice, and `build-epic`'s before-release work, start in fresh sessions.
3. **The next slice.** When `build-epic` is running this slice, don't ask: `build-epic` starts the next slice. When run-slice runs alone:
   - With `log_and_review`, this is the slice's review: in one message, show `slice-handoff`'s sorting table (as decided), every row of the decisions log, and the row "start the next slice: yes" (logged like the others), and stop for the user's answers. Carry out what they reverse, then start the next slice unless they reversed that row.
   - With `each`, ask the user whether to start the next slice, in the same message as `slice-handoff`'s sorting table. Never start it on your own.

## Cutting a slice

A slice is cut to its job, not trimmed, when either of these happens:
- **It has run for twice its budget,** counted from the start time in the state file, leaving out the time stopped for the user (a real stop, the apply checkpoint, an `each` checkpoint, a blocker only the user can clear), which the state file records. Check at every wake: each session's report, each idle notice, each watcher line and the watcher's expiry (the update prompt carries the budget for this).
- **The user says it's taking too long,** in any words ("this is taking way too long", "why is this still going", "can we wrap this up"). Cut in that same turn. Don't trim one item and carry on, and don't ask what to cut, or whether to.

The cut:
1. **Stop everything a criterion doesn't need:** fixes outside step 3's fix-now rule, queued reviews (step 4's review of a fix included), polish, extra exploration. Tell each session what to stop, in one message each.
2. **Ship what meets the story's acceptance criteria.** Only the fix-now findings (step 3: a severity in `bugs.fix_now_severities` the slice introduced or that blocks the goal) carry on, and the work on any criterion that isn't met yet, until the user answers for it (below). No other fix rounds run, and fixes made after the cut aren't reviewed again.
3. **File everything else as tickets with a severity** (step 3 and step 4): each stopped finding and fix, and each polish item a session started or offered, so nothing stopped is lost; each with the epic as parent and a "relates to" link to STORY. File only what has no ticket yet, searching first. A finding whose ticket you've found (the state file, the checkpoint comment, or the search) is already filed: it gets a comment on its ticket saying work on it stopped at the cut, and stays open. Show it in the cut's table as filed, with its ticket and severity. An older fix-now severity goes before release, as step 3 says.
4. **Log the cut as a decision** ("Checkpoints: decide, log, review"): what set it off (twice the budget, or the user's words), what stopped, and where each item went. With `planning.checkpoints: each`, record it in the state file and a `run-slice checkpoint:` comment instead.
5. **Tell the user** in one short table what was cut and where each item went, then go on to step 6 with what's left: a stopped item counts as ticketed.

**A cut that would drop an acceptance criterion is a real stop:** it changes the story's scope. Any criterion not met at the cut is one, since shipping what meets the criteria leaves it out; don't wait to see whether the next attempt passes. Ask the user now, for each such criterion only, with a recommendation and why: finish it (what it still needs, and about how long) or move it out of the story into a follow-up ticket. Carry out and log the rest of the cut meanwhile, without asking about it. Never drop a criterion yourself.

## Progress updates while sessions work

Whenever you've sent work to a session and are waiting on it (a kickoff, fixes, exploratory testing, a rebase), keep the user posted without being asked; the user shouldn't have to request it. Nothing runs on a timer: you wake when something happens, and each wake gives the user one update.

- **Arm the watcher** as soon as you send the work: a `Monitor` running `watch.py` from this skill's folder, for the sessions you sent work to, their branches, and their PRs once there are any, with a timeout of `planning.heartbeat_minutes` (default 30; `Monitor` stops at 30 at most, so a larger value means 30). Set `Monitor`'s `timeout_ms` to `heartbeat_minutes` × 60000 (1800000 for 30): left out, it's 5 minutes, the cadence this replaces.

  ```
  python3 <this skill's folder>/scripts/watch.py --repo <owner/name> --session "<session name>" --branch <branch> [--pr <number>] --state <team.state_dir>/<LOG>-watch.json
  ```

  Repeat `--session`, `--branch` and `--pr` for each one; a branch or PR in another repo is `<owner/name>:<branch>` or `<owner/name>#<number>`. The script prints a line only when something changed: a PR's checks all reached a final state (or a re-run finished), a PR turned DIRTY, a watched branch got a new commit, a session went from busy to idle (or isn't listed any more), every session has been idle, with no new commit and no checks running, for 15 minutes or more (a stall), or a repo or branch it was given doesn't resolve. When nothing changed it prints nothing, and you aren't woken. When a session opens a PR, stop the watcher and arm it again with the PR. Give every re-arm (after an expiry, or with a new PR) the same `--state` file, so the stall clock goes on counting and a heartbeat under 15 minutes still sees a stall. Tell the user once that updates are on, that they come when something changes or at the heartbeat, and that "stop" ends them.
- **Leave the watcher's pace alone.** It waits 2 minutes or more between looks, with one `gh` call per PR (and per branch without a PR) each time, because every session on the account shares its GitHub API limit; when `gh` reports the limit used up, it waits for the reset instead of retrying, and says so once. Don't give it a shorter `--interval`, and don't poll yourself (`ListAgents`, `ps`, or `gh` in a loop).
- **The heartbeat** is the watcher's timeout: when it passes, `Monitor` says the watch expired, which wakes you once even when nothing printed.
- **Every wake gives one update:** a watcher line, the watcher's expiry, a session's report, or an idle notice. Follow the update prompt below, with `{STORY}`, `{EPIC}`, `{SESSIONS}`, `{LOG}`, `{STATE_DIR}` and `{BUDGET}` (the slice's budget in hours, step 1; empty when no slice is in progress, which means no cut) filled in: give the user one update in its three formats and append its line to the updates log. After an expiry, arm the watcher again while work is still outstanding.
- **Take the one obvious next step.** When a wake shows a session stuck with one obvious next step, take it, and say so in the update: a PR that turned DIRTY (it conflicts with its base) gets a rebase onto that base (send its session the rebase, the `stacked-prs` way), and a session idle without its report is asked once for it. Don't ask the user first. A step with more than one reasonable choice is a decision, not an obvious step: it goes in the update, decided by the skill's rule for it. Never do a session's work yourself.
- **Read what you can see, not the sessions.** Don't message a session to ask how it's doing. If the config has `stack.telemetry`, read it from `stack.owner_repo` with `stack.telemetry.logs` and `stack.telemetry.traces` (`stack.telemetry.note`): report only what's new since the last update, group repeats with a count, and flag anything that looks like a bug in this slice or a problem with the stack. Errors no session has mentioned are worth the user's attention.
- **Log skill gaps** you notice in `<team.state_dir>/lessons.md` (date, slice, what happened, skill affected, possible change).
- **Stop the watcher** (`TaskStop` on its monitor) when nothing is outstanding (every session you sent work to has reported, the slice is done, or the user says stop) and before you show the user a stop (a checkpoint that needs them, a blocker only they can clear), and delete its `--state` file. Arm it again when you next send work.

### The update prompt

```
roost progress update for {STORY} (epic {EPIC}). Message a session only to take one obvious next step (below).

The slice's budget: {BUDGET} hours. If that's empty (no slice is in progress: build-epic's before-release work, or run-bug), there's no budget: skip this paragraph, cut nothing and give no time used. Otherwise first work out the time used so far, from the start time in {STATE_DIR}/{STORY}.md, leaving out the stops for the user it records. If it's twice the budget or more, write no update: cut the slice now, as the run-slice skill's "Cutting a slice" says. Otherwise put the time used in the update, for example "2h 10m of 4h".

Check the evidence first: what woke you (the watcher's line, its expiry, a report or an idle notice), each session's transcript tail and last-activity time ({SESSIONS}; find a transcript by its session id in any ~/.claude/projects/*/ folder, since a session in a worktree keeps it under the worktree's folder), new commits on the slice's branches, each PR's checks and mergeStateStatus, open review threads, whether every stack.services URL answers, the stack's telemetry if the roost config has stack.telemetry, and any reports or idle notices received. Never report "working" without that check.

If a session is stuck with one obvious next step (its PR is DIRTY, so its branch needs a rebase onto its base; or it went idle without its report), take it now, before you write the update: send that session the one instruction, without asking the user and without holding it for more checks, and say in the update, in one line, what you sent, for example "Asked the Web session to rebase PROJ-2789-frontend onto its base and resolve #613's conflicts." Anything that needs a choice goes in the update instead.

Then write exactly one of these three updates. Choose in this order: YOUR TURN if anything needs the user (new, or still unresolved from an earlier update); otherwise STALLED if work is stalled; otherwise moving. Each is its heading, then directly under it the status table from the roost-config skill's "The status table": an empty header row, then these four rows, always in this order:

   | | |
   |---|---|
   | ✅ **Done** | What finished since the last update, or "Nothing new" |
   | 🔄 **Now** | What's running, and who's running it |
   | ⏭️ **Next** | What happens next, each step with who does it ("I", a named session, or "you"), and when the user will hear |
   | 🙋 **You** | **Nothing to do right now.** Or a numbered list of actions, each bolded, saying exactly what and where |

1. Nothing needs the user:

   #### 🟢 HH:MM · {STORY} · moving
   Then the table, its You row "**Nothing to do right now.**"

2. Something needs the user (a decision, a sign-in, a credential, a production query or change). Its actions go in the You row as a numbered list, each bolded, saying exactly what and where, for example `! aws sso login --profile X`. Also send a PushNotification whose single line starts with the first action.

   ## 🙋 YOUR TURN · HH:MM · {STORY}
   Then the table. Now says what's waiting on the user, and Next what happens once they've done it.

   Use this heading for nothing else. While anything in it is unresolved, repeat it in every update, showing only what's still open.

3. Stalled: no session activity and no commits for 15+ minutes while work is outstanding.

   ## ⚠️ STALLED · HH:MM · {STORY}
   Then the table. Now says who stalled, since when, and the evidence (last transcript activity time, last commit); Next says the obvious next step you took, if any, and what happens after it.

Rules for all three:
- The update is the whole reply: nothing before or after it, and no explaining what you left out.
- One short line per cell; plain words, no jargon. Status details that don't fit (each check, each commit) go in the log line.
- Every Next step names who does it: "I", a named session, or "you". Never "we".
- "Nothing to do right now" appears only in the You row, nowhere else in the update.
- Name every ticket by its key and its summary, "PROJ-2789 (API keys page)", never the bare key, unless the roost config sets tickets.name_with_summary to false.
- Every heading carries the current time (HH:MM, local) and {STORY}: first in the moving heading, right after the label in the other two.
- Don't paste earlier updates under the new one; the log file keeps the history.
- Append one line per update to {STATE_DIR}/{LOG}-updates.md: "- HH:MM · {STORY} · what's happening · what's new".
```

`{LOG}` is the story's key when `run-slice` runs on its own, and the epic's key when `build-epic` runs it (`build-epic` keeps one log for the epic). `{SESSIONS}` names each session you sent work to.

### Examples

Nothing needs the user:

```markdown
#### 🟢 13:05 · PROJ-2789 · moving
| | |
|---|---|
| ✅ **Done** | The API session pushed a fix for one Copilot thread on #603 |
| 🔄 **Now** | The API session: fixing the other Copilot thread; #603 CI 8/11, passing so far. The UI session: writing the create-dialog tests |
| ⏭️ **Next** | 1. The API session pushes its last fix. 2. I check #603's review threads and CI once they're done, and you hear from me then |
| 🙋 **You** | **Nothing to do right now.** |
```

Something needs the user (and a PushNotification: "Run aws sso login --profile beakpoint-dev in the API session"):

```markdown
## 🙋 YOUR TURN · 14:10 · PROJ-2789
| | |
|---|---|
| ✅ **Done** | #603's checks passed, 11 of 11 |
| 🔄 **Now** | The API session: blocked, its AWS session expired. The UI session: waiting on the API session's endpoint |
| ⏭️ **Next** | 1. Once you've signed in, the API session runs the pricing import tests. 2. I report when they finish |
| 🙋 **You** | 1. **Sign in to AWS in the API session.** In its terminal, run `! aws sso login --profile beakpoint-dev`. 2. **Approve the workflow run on #604.** Open the PR's Checks tab and choose "Approve and run". |
```

Stalled:

```markdown
## ⚠️ STALLED · 13:40 · PROJ-2789
| | |
|---|---|
| ✅ **Done** | Nothing new |
| 🔄 **Now** | Nothing: the UI session stalled at 13:20. Its transcript was last active at 13:19, its last commit (a1b2c3d, "test: create dialog") at 13:12 |
| ⏭️ **Next** | 1. I asked the UI session for its report. 2. You hear from me when it answers, or at the next heartbeat |
| 🙋 **You** | **Nothing to do right now.** |
```

## Report to the user

Every reply opens with the status table ("The status table" in `roost-config`): its 🙋 **You** row holds anything the user must do, or says **Nothing to do right now.**; every ⏭️ **Next** step names who does it. When this run can't reach the tracker, GitHub or the sessions, or can't run a command or a tool a step needs (arming the watcher, say), say so once, in one line, at the end, and still give each row's decision, and each step you take, as what you do and what carrying it out involves; don't lead with what didn't happen, and don't list the decisions again as things that didn't happen ("filed nothing, logged nothing", "none of this is armed"), which reads as if they weren't decided. When the user has told you what this run can't do, they know: don't say it back to them at all. Below the table, lead with where the slice is ("PROJ-2788 (API key on Get started): backend done, frontend running"), then a short table of what each session last reported. Keep a running status table during the run, one column per session:

| Step | API session | UI session |
|---|---|---|
| Kickoff | done, #NNN | running |
