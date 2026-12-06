# Faster, cheaper roost runs without losing quality (#160)

The design for epic [#160](https://github.com/Beakpoint-Insights/roost/issues/160). The epic's description has the problem, the Saturdays measurements, the goals and the scope; this doc records how each story is built and why. Each story is one slice, built in this order: #155, #158, #159, #153, #157, #151, #154, #156, #152.

## What it does

The checks that catch problems stay as they are: review-epic at high effort with `/security-review`, a regression test for every finding, and the user's review of every decision before release. What goes is the work around them that doesn't catch problems:

| Today | After this epic | Story |
|---|---|---|
| One repo session builds every slice, and its context only grows | A fresh, named background session for each slice, started by the orchestrator | #155 |
| Every slice stops twice for the user, and the next slice waits | The orchestrator decides with the skill's recommendation, logs it, and the user reviews the log before release | #158 |
| The user repeats the naming and severity rules in every session | Both rules are config, on by default, and every skill follows them | #159 |
| No budget; "too long" gets small trims | A time budget for each slice; at 2x, or when the user says it's too long, the slice is cut to its job | #153 |
| A high-effort review of every round of fixes | One review per slice; each fix is proven by a test, not reviewed again | #157 |
| Every job gets all seven phases | A size call first, and a fast path for small jobs | #151 |
| A 5-minute cron re-reads the orchestrator's whole context | A watcher script that wakes the orchestrator only when something changed, with a 30-minute heartbeat | #154 |
| Full-size screenshots ride along in the repo session's context | A subagent takes, reads and judges them, and returns text | #156 |
| Nobody asks whether a tool already exists | "Existing tools considered" in the design and the plan, checked at review | #152 |

## How a slice runs afterwards

```mermaid
flowchart TD
  S[Size call on the epic<br/>budget, path] --> K
  K["Start a fresh session per repo<br/>claude --bg --name 'KEY repo'"] --> B[Build: kickoff, push]
  B --> R["One /code-review of the slice<br/>(medium for small, high otherwise)"]
  R --> F["Every finding filed with a severity<br/>0-2 fixed now, test-first<br/>3-4 filed and left"]
  F --> E[Exploratory: charters in a subagent]
  E --> D{Done?}
  D -->|over 2x budget| C[Cut to the job, file the rest, log it]
  C --> H
  D -->|yes| H[slice-handoff, then retire the slice's sessions]
  H --> K
  R & F & E -.-> L[(Decisions log<br/>state file + epic comment)]
  L --> V[User reviews the log before release QA,<br/>and later rows before the release call]
  W[Watcher script via Monitor] -.wakes on change or stall.-> B
```

## Config

New keys, all optional, with defaults that turn the new behaviour on. A team that wants today's behaviour sets them back.

```yaml
planning:
  sessions: fresh_per_slice      # or: reuse (today's behaviour)          #155
  checkpoints: log_and_review    # or: each (stop at every checkpoint)   #158
  heartbeat_minutes: 30                                                  #154

tickets:
  name_with_summary: true                                                #159

bugs:
  file_all: true                                                         #159
  fix_now_severities: [0, 1, 2]                                          #159
```

## Decisions

### 1. A fresh session per slice, started by the orchestrator with `claude --bg` (#155)

- **Chosen:** when a repo's kickoff is next, the orchestrator starts one background session for it, in that repo's directory, with a short check as its first message and no work: `cd -- '<repo directory>' && claude --bg --name "<KEY> <repo.session>" [--plugin-dir <checkout>] "$(cat <<'EOF' … EOF)"`. The message goes through a quoted heredoc and the directory in single quotes, so nothing in either is run or expanded by the shell. The name carries the story key, so `ListAgents`, `claude agents` and the user's IDE all show which slice it's for. `--plugin-dir` is passed when the orchestrator itself runs a checkout, so the new session runs the same roost.
- **Check, then send:** the session replies by `SendMessage` with its directory, whether it's busy, and which roost it runs. Only once that check passes does the orchestrator send the slice's whole brief by `SendMessage`: the kickoff comment, the epic's Carry-over comment and the branch, with the report request. No reply within 5 minutes is a blocker (usually a permission prompt), and nothing is sent until it replies.
- **The same sessions elsewhere:** build-epic starts `<EPIC> <repo.session>` sessions the same way for planning and the before-release work, run-bug starts `<BUG> <repo.session>` ones for a fix, and review-epic run on its own starts and stops its own.
- **Retiring:** once `slice-handoff` has run and the next kickoffs are current (or, for the last slice, once it has finished), the orchestrator runs `claude stop <id>` on the sessions it started for the finished slice, by the ids its state file records. `stop` keeps the conversation (`claude attach` or `claude --resume` reopens it). The orchestrator never stops a session it didn't start: the state file records the ids it started.
- **Checked on 2026-12-05 (Claude Code 2.1.337):** a session started with `claude --bg --name "roost-160 bg probe"` in this repo appeared in `ListAgents` as `bg`, received a `SendMessage`, replied with `SendMessage`, and was retired with `claude stop` and `claude rm`.
- **Within a slice,** fix rounds and exploratory testing go to the same session. Only a new slice starts fresh.
- **When it can't start one** (the directory isn't a trusted workspace, an older Claude Code with no `--bg`, or the session doesn't appear in `ListAgents` within a minute), it's a blocker: the orchestrator tells the user the exact `claude --name ...` command to run in that repo and waits, as step 0 does today.
- **Permission prompts:** a background session's prompts wait for the user. The orchestrator says `claude attach <id>` in its 🙋 **Your turn** block when a session is blocked on one.
- **Considered:** sending `/clear` to the existing session. Rejected: a cross-session message arrives as text in the receiving session's conversation, not as a command its CLI runs, and nothing confirms that the slate was wiped. Asking the user to open a session for each slice: it works, but adds a manual step to every slice, so it's the fallback. Relying on compaction: lossy, and it's what the Saturdays numbers measured.
- `planning.sessions: reuse` keeps today's behaviour: the user's open sessions, found by `ListAgents`.

### 2. Decide, log, and review before release (#158)

- **Chosen:** with `planning.checkpoints: log_and_review` (the default), run-slice's checkpoints (step 3's review list, step 5's exploratory bugs) and the "start the next slice?" question no longer stop. The orchestrator takes the skill's own recommendation for each row and carries on.
- **The log:** every decision goes into `<team.state_dir>/<EPIC>-decisions.md` (or `<STORY>-decisions.md` when run-slice runs alone), and into one **Decisions** comment on the epic, edited in place, so a session on another machine can read it. One table: **#**, **Story**, **Question**, **Options**, **Picked**, **Why**, **Outcome** (commit, ticket or reason), **Reviewed** (blank until the user reviews it). The `run-slice checkpoint:` comment on the story still records the slice's rows, so `slice-handoff` and Status read the same thing they do now.
- **Real stops stay:** the plan approval; the apply checkpoint for a repo with `apply_gate` (it changes real infrastructure); anything that changes product scope (dropping or adding an acceptance criterion or a story) or spends money; blockers only the user can clear (signing, sign-ins, permission prompts); and close-out.
- **The review:** build-epic shows the decisions table before release QA, as one checkpoint, and the rows added after it (QA's bugs and their fixes) in a short second review before the release call. A row the user reverses becomes a "fix now" item for the session that owns it, fixed before release. When run-slice runs alone, the review is at the end of the slice, in the same message as `slice-handoff`'s sorting table.
- **Considered:** reviewing decisions at close-out instead. Rejected: by close-out, the release QA has already run against code that a reversal may change.
- `planning.checkpoints: each` keeps today's stops.

### 3. The team's standing rules are config (#159)

- **Naming:** with `tickets.name_with_summary: true`, every ticket a skill writes in text for a person (a status table, a `Next:` line, a checkpoint row, a kickoff, the Carry-over comment, a close-out comment) is written as its key and its summary: "#155 (run-slice: a fresh repo session for each slice)". In a table with a **Key** column and a **Summary** or **Item** column, the row carries both, and that's enough. `roost-config` states the rule once; each skill's templates are changed to follow it.
- **Severity:** a five-level scale in `roost-config`, used by every skill that finds problems. It's the scale Saturdays already uses, with its label names and definitions:

  | Severity | Label | Means |
  |---|---|---|
  | 0 | `severity:0-critical` | System crash, data loss, or core functionality completely broken; testing cannot continue. |
  | 1 | `severity:1-major` | Major feature fails with no workaround, or severe service degradation. |
  | 2 | `severity:2-medium` | Functional defect exists, but a temporary or acceptable workaround is available. |
  | 3 | `severity:3-low` | Small annoyance, UI/UX glitch, or minor error with little impact on core usage. |
  | 4 | `severity:4-trivial` | Typos, misaligned text, or visual styling issues that do not affect functionality. |

  Every finding gets one severity, a single number with its one-line reason. A security finding is judged the `triage-ticket` way (is it real, who could exploit it, how bad) and is severity 0 or 1 when it's real, never lower; the fixing session's test, written first, confirms it.

  With `bugs.file_all: true`, every finding becomes a bug ticket with its severity, under the epic, linked to the story. The tracker adapters get a "Severity" row: on GitHub, the label above (a team's existing `severity:<n>-*` label is used when there is one; a missing one is created with the description above); on Jira, the same labels. Severities in `bugs.fix_now_severities` are fixed now, without asking, with one limit: inside a slice (run-slice) or a bug fix (bug-bash, run-bug), that's only a finding the work introduced or one that blocks its goal. An older one is filed for before release and fixed in build-epic's before-release work, so a fix loop ends; review-epic and release-qa, which run before release, fix every one now. The rest are filed and left. These are logged in the decisions table (decision 2) like every other decision; with `planning.checkpoints: each`, the severity is the recommendation and the user decides.
- **Who applies it:** run-slice, review-epic, release-qa, bug-bash and run-bug.
- **Checked by evals:** a grader that fails any output naming a ticket by its bare number.

### 4. A time budget, and a cut instead of a trim (#153)

- **The budget** is in hours, stated at kickoff: the orchestrator records it in the state file and posts it on the story as one `budget:` line ("budget: 4 hours, from the epic's size call" or "budget: 4 hours, estimated from the story"), which a resume reads back. It comes from the epic's `size:` comment (decision 6): the story's own line on the full path, or the whole budget on the fast path. Without a size call, the orchestrator estimates it from the story and says so.
- **Checked at every wake:** the progress update prompt carries the budget and works out the time used, leaving out the time stopped for the user. With no slice in progress (build-epic's before-release work, run-bug), the budget is left empty and nothing is cut.
- **At 2x the budget,** the orchestrator cuts: what meets the story's acceptance criteria ships; everything else becomes a ticket with a severity (decision 3), and the cut goes in the decisions log. Dropping an acceptance criterion is a scope change, so that's a real stop (decision 2).
- **"This is taking too long"** (or words to that effect) from the user is the same cut, in the same turn. Not a trim.
- **Review effort follows size:** a small slice gets `/code-review` at medium effort, once per story (never per task); others at high effort (decision 5).
- **One full local suite run before the single push** of a fix round, not one per fix.

### 5. One code review per slice; fixes proven by tests (#157)

- **Chosen:** step 2 runs one `/code-review` on the whole slice diff once it's built. Each finding is filed with a severity (decision 3); fix-now ones are fixed test-first, one commit each, and the test written for a finding is what proves it fixed.
- **No review of fixes,** unless a fix adds new logic (a new branch, function or data path, not just a guard or a corrected condition) or touches a file the first review didn't cover. The session says which in its fix report, and the orchestrator checks the fix commits' files against the reviewed diff.
- **Two rounds in one component:** after a second round of findings in the same component, the orchestrator recommends a structural fix and one review of the whole component instead of another diff review.
- **Removed:** run-slice step 6's "fixes made since the slice's code review were reviewed too" bullet. Copilot reviews stay (they cost the team no tokens); accepted Copilot fixes follow the same no-re-review rule.
- **What still catches what the slice review misses:** review-epic, unchanged.

### 6. A size call before shaping, and a fast path (#151)

- **The size call** is shape-epic's first output, before phase 1: the job the user sees, the smallest change that does it, existing tools that already do it, a time budget in hours, and the path (fast or full). It's posted as a `size:` comment on the epic and recorded in the state file.
- **Fast path:** a job of one story with a budget of a day or less. One story under the epic, with acceptance criteria and one test; no design doc unless there's a decision a later reader will ask about; no build guide; no tech lead prompt. shape-epic writes the story's kickoff comment itself (one per repo), and build-epic sends it straight to one run-slice.
- **Scope beyond the job** (a CI check, a refactor, edge-case hardening the size call didn't name) is proposed as a follow-up ticket, not a story.
- **build-epic** reads the `size:` comment first. Without one, it stops and asks for the size call.
- **Overlap:** #97 (A lighter path for changes too small to be an epic) is a whole lighter workflow; this is a fast path inside shape-epic and build-epic only.
- The local hook `~/.claude/hooks/roost-size-gate.sh` that does a version of this can be removed once #151 ships; that's the user's change, not this epic's.

### 7. A watcher script instead of the 5-minute cron (#154)

- **Chosen:** the orchestrator arms a `Monitor` running `skills/run-slice/scripts/watch.py` (a new script, Python 3 with the standard library only, like roost's other scripts, with ordinary tests run on every PR). It prints a line only when something changed: a PR's checks finished, a new commit on a slice branch, a session went idle without reporting, or no session activity and no commits for 15+ minutes while work is outstanding. Silence prints nothing, so the orchestrator isn't woken.
- **The heartbeat:** a `Monitor` expires after 30 minutes at most and says so, which wakes the orchestrator once. That's the heartbeat: it checks once, gives one 🟢 / 🙋 / ⚠️ update, and re-arms. `planning.heartbeat_minutes` sets a shorter timeout if a team wants one.
- **Session reports and idle notices** still wake it, as now. Each wake gives the user one update, in today's three formats.
- **Not read-only any more:** when a wake shows a session stuck with one obvious next step (a rebase, a nudge to report), the orchestrator takes it and says so.
- **Considered:** a 30-minute `CronCreate`. Rejected: every tick still re-reads the whole context; the watcher only wakes it when something happened. A small-model subagent per tick: it still needs the orchestrator to wake to start it.
- **Applies to** run-slice, build-epic and run-bug, which all use run-slice's progress updates today.

### 8. Screenshots judged in a subagent (#156)

- **Chosen:** release-qa steps 3 and 4 run each charter in a subagent (the `Agent` tool), which drives the browser, takes and reads the screenshots, and returns text: what was checked, what failed, the bug filed, and the screenshot paths. The repo session's context gets the text only.
- **When the main session must look at an image,** it shrinks it first with `skills/release-qa/scripts/shrink_image.py` (a new script, standard library only), which calls whichever of `sips` (macOS), ImageMagick or Python's Pillow is installed, to 800 px on the long side.
- run-slice step 5 runs release-qa steps 3 and 4, so it gets this for free.

### 9. Existing tools considered (#152)

- shape-epic phase 3 and the tech lead prompt template get a required **Existing tools considered** section: for each piece of tooling the epic needs (a CI check, a linter, a scanner, a generator, a script), the established tools that do it and which one is used. A hand-written one only if none fits, with why.
- build-epic's plan checkpoint shows the section; the tech lead's plan review checks it's there.
- review-epic's and run-slice's `/code-review` briefs add: "flag new hand-written tooling that duplicates an established tool".
- This doc follows its own rule: the heartbeat uses Claude Code's `Monitor`, fresh sessions use `claude --bg`, and image shrinking uses `sips`, ImageMagick or Pillow.

## Changes elsewhere

- `roost-config`: the new keys (Config), the naming rule, the severity scale; `config-schema.md`; `examples/config.example.yml`; `.roost/config.yml` doesn't need them (the defaults apply).
- Tracker adapters: a "Severity" row in `tracker-github.md` and `tracker-jira.md`.
- `setup`: asks about `planning.checkpoints` and `bugs.fix_now_severities` only when the team wants something other than the defaults.
- `README.md` and `CONTRIBUTING.md`: what a run looks like now.

## Not in this epic

- Keeping orchestrators on the skills after a compaction: #150 (Keep orchestrators on the skills: a guard hook, a post-compaction reload, and a per-slice step checklist).
- A whole lighter workflow: #97 (A lighter path for changes too small to be an epic).
- Filing bugs reported only in chat, beyond decision 3: #53 (Bugs found during a slice are fixed or reported in chat but never filed in the issue tracker).
- Status drift in long runs: #50 (Status answers drift from the run-slice / build-epic Status format during long runs).
- Removing the user's local hooks (`roost-size-gate.sh`, Saturdays' naming Stop hook) once this ships.
