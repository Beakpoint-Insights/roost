---
name: roost-config
description: Load the team's roost config (which tracker, which repos and sessions, the local stack's commands, branching rules, deploy and design details) and the adapter notes for its tracker and test tool, and the team's standing rules the other skills follow (how tickets are named, and bug severities). Every other roost skill uses this first, before it reads or changes anything. Use it directly only when the user asks "what does roost know about our setup?" or "which config is roost using?"; a question about where a story or epic stands is run-slice's.
user-invocable: false
---

# Roost Config

roost's skills describe a way of working. Everything specific to one team (its tracker and project, its repos, its local stack, its branching and deploy rules, its design system) lives in one config file. Load it before doing anything else, and use its values wherever a skill names a config key.

**This skill only loads the config and states the rules; it does no work.** When the request came straight here and it's about work (where a slice or epic stands, a checkpoint's findings, a bug to fix), invoke the skill that does it next (`run-slice`, `build-epic`, `review-epic`, `run-bug`, …) with the Skill tool, and answer by that skill.

**Read the config before any other call.** Don't send a tracker, GitHub or other tool call in the same batch as reading the config, and never guess a value it holds (a site, a cloud ID, a project key, a repo name). Wait for the config, then use its values.

## 1. Find the config

Use the first one that exists:

1. A path the user gave in this conversation.
2. The `ROOST_CONFIG` environment variable (`echo "$ROOST_CONFIG"`).
3. `.roost/config.yml` in the current directory or the nearest parent that has one (stop at the repo root).
4. `~/.claude/roost/config.yml` (often a link to the team's shared config in its private repo).

Read the whole file. Say in one line which file you're using, and its `team.name`, when the user asks, when it isn't the one they'd expect, or when more than one of these places has a config (for example `$ROOST_CONFIG` names one team's and `~/.claude/roost/config.yml` another's), so nobody runs one team's work on another's config.

**One machine, several teams.** A session outside every repo (an orchestrator) finds only `$ROOST_CONFIG` or `~/.claude/roost/config.yml`. To work for a team whose config isn't the one in `~/.claude/roost/config.yml`, start the session with `ROOST_CONFIG=<path to that team's config> claude`, or name the path in the conversation.

**Orchestrators record their config.** `run-slice` and `build-epic` write the config's path and `team.name` into their state file when a run starts. On a resume, if the config you loaded isn't the recorded one, stop and say which each is: the run continues on the recorded config once the user names it, or on the new one if they say so.

**If there's none,** stop: say roost has no team config yet and that `/roost:setup` makes one. Never fill a missing value in from memory, from the example config, or from another team's config.

**The config you found is the config.** Use its values as they are, even when they look made up: a config the user names may be the example one (`examples/config.example.yml`, the made-up Acme team), and that's their choice. Don't stop to ask whether it's "really" theirs, and don't check it against who the user seems to be (their email, signed-in accounts, other configs on the machine). If a value is wrong, the first call that uses it fails and says so; report that then.

**Then apply this machine's overrides for this team.** They hold only the values that differ on this machine (for example, a local database instead of the shared one). Overrides belong to one team, so another team's never apply:

1. `~/.claude/roost/local/<team.name>.yml`, if it exists. Use it, and ignore `local.yml`.
2. Otherwise `~/.claude/roost/local.yml`, if it exists, but only if its `team.name` is this config's `team.name`, or it has no `team.name` (the older form). Skip one that names another team. For the older form, say once that it applies to every team's config on this machine, and that moving it to `~/.claude/roost/local/<team.name>.yml` makes it this team's only.

The override's values win over the team config's:

- a mapping is merged key by key, so `stack.database.local` in an override changes only that key;
- any other value, a list included, replaces the team config's value whole;
- `repos` entries are matched by `name`, so an override can change one repo's keys without restating the others.

Use the merged result everywhere. When a value you act on came from an override, say so once, naming the file ("using this machine's database, from `local/Acme.yml`"), so nobody mistakes it for the team's.

## Which roost is running

Sessions can run different roosts: the installed plugin, or a checkout loaded with `claude --plugin-dir <checkout>` for that session only. Work out which one this session runs from this skill's own base directory, `<plugin root>/skills/roost-config`:

- **The version:** `version` in `<plugin root>/.claude-plugin/plugin.json`.
- **Installed or a checkout:** it's a checkout when `git -C <plugin root> rev-parse --show-toplevel` is the plugin root. Then add its branch, short commit, and whether it has uncommitted changes (`git -C <plugin root> status --porcelain`).

Write it as one line: "roost 1.0.0, installed" or "roost 1.0.0, checkout at ~/src/roost, main@66cdcd9, uncommitted changes". Give it when the user asks which roost or which version is running. Orchestrators record it (see `run-slice`).

## 2. Check it's supported

| Key | Supported now | Not yet |
|---|---|---|
| `tracker.kind` | `jira`, `github` | `linear` |
| `tests.kind` | `xray`, `evals`, `repo-gherkin` | `none` |
| `vcs.stacking` | `gh-stack`, `none` | `graphite` |

If the config names one that isn't supported yet, stop and say which key and value, and that roost doesn't support it yet.

**Keys a tests kind needs.** With `tests.kind: repo-gherkin`, at least one repo needs both `e2e.scenarios_dir` and `e2e.run_tags` (a repo with only one of them doesn't count). If none has them, stop and say so, naming both keys. Suggest values only from what the user or the repo shows (a Cucumber config, a test script), for them to confirm; never go on with guessed values as if they were in the config.

**Skills the config names must be installed.** When a step uses a skill the config names (for example `roadmap.skill`) and it isn't in this session's skill list, stop that step and tell the user which skill is missing and which plugin provides it. Don't look for its files on disk or do the step from memory: a fix that only works on this machine is worse than a clear stop. Carry on with steps that don't need it.

## 3. Read the adapter notes you'll need

In this skill's `references/` folder:

- `config-schema.md`: what every key means, and its default. Read it when a key's meaning isn't obvious from its name.
- The tracker adapter for `tracker.kind`, before any tracker change: `tracker-jira.md` or `tracker-github.md`. Each says how to do every tracker operation (create, set a parent, edit a comment in place, attach a file, change a status, link, search) and how its keys are written.

The skills say *what* to do in tracker-neutral words (a ticket, a comment, attach a file to the epic, move it to a status); the adapter says *how*, and how its keys are written ("Keys").
- The tests adapter for `tests.kind`, before touching tests: `tests-xray.md` (Xray tests and their Cucumber scenarios), `tests-evals.md` (eval cases in the repo), or `tests-repo-gherkin.md` (Cucumber scenarios in the repo's own `.feature` files). Each says what a test is, and its operations ("A story's tests", "Read a test's scenarios", "Run a test", "Mark a test automated", "Create a test", …) say how to do each thing the skills ask, with this team's tests.

## How skills refer to the config

A skill writes a config key in backticks, for example `tracker.statuses.ready_for_release` or `stack.services`. Use the value from the config. A few names come up everywhere:

- **The project and its keys:** where the tracker's tickets live, and how a key is written, are in the tracker adapter ("Keys"). The skills' examples write keys as `PROJ-1234`.
- **The repos:** the `repos` list. Each has a `name`, a `role`, an `order`, and a `session` name (for example "API session"). "Each repo, in order" means by `order`. A repo with `depends_on` waits for those repos' work and follows its `contract` to consume it.
- **The lead repo:** `planning.lead_repo`, where the tech lead plans, the plan and runbooks live, and the stack's owner usually runs. Default: the repo with the lowest `order`.
- **A repo's session:** the Claude session whose working directory ends in that repo's `name`.
- **The local stack:** `stack`. Its `services` are what "the stack answers" means; its commands start, inspect and migrate it. `stack.never` lists commands not to use, and `stack.test_data` says how to put data into it. A repo with `local_stack: false` (an infrastructure repo, say) neither runs on it nor uses it: leave the stack's instructions, checks and browser testing out of everything sent to its session.
- **Sections a config can leave out:** `stack`, `deploy`, `design`, `qa` and `roadmap`, and a repo's `e2e` (a plugin or a library may have none of them). A step that needs one the config doesn't have is skipped, and the skill says once what it skipped and why ("this config has no local stack, so there's nothing to start or check"). A missing key is neither true nor false: "if `deploy.migrations_run_on_deploy` is false" doesn't apply when there's no `deploy`. With no `stack`, every repo is treated as `local_stack: false`. When a skill can't do its main job without one (`write-runbook` without `deploy.runbooks`), ask the user for the value once, as for any key that isn't set.
- **Without stacking** (`vcs.stacking: none`): there are no stacks. Wherever a skill says "the stack", "on the stack" or "the epic's stack", read: each branch starts from `main` and is its own PR against `main`, and "the epic's stack" is the epic's set of PRs. Nothing is rebased, linked or merged as a stack: `stacked-prs`' stack steps and "One deploy per stack" don't apply; its rules for commits, PR titles and the Release order comment do. A branch that needs another branch's code starts from that branch, and its PR, against `main`, says it waits for that one ("Waits for #<PR>"); once that one merges, rebase it onto `main`. Nothing waits for a merge before it can start, so a slice's later repos aren't held up by a review that comes after them. `review-epic` covers every PR the epic has, merged or open (the Release order comment lists them), not `main...<top branch>`. "Ready for release" means merged, waiting for the release: so before a story or bug moves to `tracker.statuses.ready_for_release` (the end of `run-slice`, `run-bug`, and the before-release work in `build-epic`), its PRs must have passed their reviews and checks, and the user merges them, in Release order. Ask them to, naming each PR, and check each one merged before moving the ticket.
- **Repos that change real infrastructure:** a repo with `apply_gate` (see below).
- **A repo's review focus:** its `review_focus`, or else `planning.review_focus`.
- **Person-owned tasks:** tickets under an epic labelled `tracker.person_task_label` (default `person-owned`). They're work no repo session can do, with a named owner and a "When" (before release, after release, or after a named slice). Never send one to a session, never move one out of its epic, and never count one as leftover work; remind its owner when its "When" arrives.
- **The state directory:** `team.state_dir`, where orchestrators keep their records. Default `~/.claude/roost/state/<team.name>/`, so two teams on one machine never share state files. Say which folder you're using the first time you read or write one.
  - **A run's record may be somewhere else.** When an orchestrator finds no state file for its ticket in this folder, before it treats the run as new or rebuilds it from the tracker, it looks for `<KEY>.md` in the other folders under `~/.claude/roost/state/` and in that folder itself. If one is there, stop: say where it is and which config it records, and carry on only once the user says which config the run uses.
  - **Older records.** Before per-team folders, a config without `state_dir` kept its records directly in `~/.claude/roost/state/`. When this team's folder is the default and that folder has state files of its own (`*.md`, not in a team's folder), say how many there are and ask the user which team they belong to. Move them into that team's folder only once the user says; never assume they're this team's, and never leave them unmentioned.

### The apply gate

A repo with `apply_gate` holds code that changes real resources when applied (OpenTofu or Terraform against a cloud account, for example), not code tested on the local stack. Its work isn't done when its PR merges; it's done when a reviewed plan is applied. Every skill follows this:

1. **The session plans, and posts the plan.** It runs `apply_gate.plan` and puts the output (or its summary of what's added, changed and destroyed, with the full output linked) in the PR. Every push that changes the plan gets a new one.
2. **Nothing is applied without the user.** No session runs `apply_gate.apply` on its own, against anything. The orchestrator stops at an **apply** checkpoint: it shows the plan's summary, anything destroyed or replaced first, and asks the user. With `apply_gate.who: user` (the default), the user applies it themselves; with `agent_after_approval`, the user may tell the session to apply that exact plan instead.
3. **Apply when `apply_gate.when` says:** `before_merge` (the default) applies the plan from the PR's head, so a failed apply is fixed on the same PR and `main` always matches what's applied; `after_merge` applies from `main` once the PR merges.
4. **Record it.** A comment on the story starting `apply:` with the date, who applied, the PR and commit, the plan's summary, and the result. Then a fresh plan should show no changes; anything else is a finding.

`deploy.runbooks.never_run_against` applies to every session, not only `pair-runbook`: a session never changes anything there itself. Reading (a plan, a describe, a list) is fine unless the user says otherwise.

When the config has only one repo, there's one session, no cross-repo handoff, and "each repo, in order" is just that repo.

## The team's standing rules

Two rules every skill follows, on by default. A team turns one off in its config.

### Naming tickets

With `tickets.name_with_summary` (default `true`), every ticket a skill writes for a person is its key and its summary: "#155 (run-slice: a fresh repo session for each slice)", "PROJ-2788 (API key on Get started)", never "#155" or "PROJ-2788" alone. That covers status tables, `Next:` lines, checkpoint and decision rows, kickoffs, reports, progress updates, the Carry-over and Left open tables, and close-out comments: anywhere a person reads it. In a table, a row with the key in one column and its summary in another (Summary, Slice, Item or Question) is enough. Pull requests, commits and branches don't need summaries. When you don't have a ticket's summary, read it from the tracker before writing the key; when you can't read it, write "PROJ-2788 (summary unknown)", never the bare key. A file path or branch named for a ticket (`PROJ-2788-frontend`, a state file) is fine as it is, but don't show a state file's path to a person in place of saying "the state file". Examples in roost's skills that show a bare key show where the key goes; write its summary with it.

With `false`, bare keys are allowed.

### The status table

Every reply an orchestrator gives the user (`run-slice`, `build-epic`, `run-bug`, `review-epic`, `close-out-epic`, `slice-handoff`, `release-qa`), quick answers and checkpoints included, and every progress update, opens with this table, so the user learns what's happening, what's next and what they must do in the same place every time:

| | |
|---|---|
| ✅ **Done** | What finished since the last reply, or "Nothing new" |
| 🔄 **Now** | What's running, and who's running it, for example "The API session: fixing 2 review threads on PR #603" |
| ⏭️ **Next** | What happens next, each step with who does it ("I", a named session, or "you"), and when the user will hear |
| 🙋 **You** | **Nothing to do right now.** Or a numbered list of actions, each bolded, saying exactly what and where |

- **The table comes first,** before any heading, prose or other table. Only a progress update's heading goes above it (`run-slice`, "Progress updates while sessions work"). Details go below it: the report's one-line outcome, its own tables, findings, evidence.
- **Always the four rows, in this order,** under an empty header row. Keep each cell short; several items in one cell are numbered in it ("1. … 2. …").
- **The You row is always there, as the last row.** When nothing needs the user, it says **Nothing to do right now.** in bold; that, or anything like it ("nothing needed", "you have nothing to do"), appears nowhere else in the reply. Otherwise it lists each action, bolded, saying exactly what and where (for a background session waiting on a permission prompt, `claude attach <id>`), and a decision with your recommendation. Don't hand the user anything you can do yourself (attaching files to the tracker, retitling a PR, checking a setting through a connected tool); only sign-ins, `vcs.signing_blocker` and decisions are theirs.
- **Every Next step names who does it:** "I", a named session ("the UI session"), or "you". Never "we", and never a step with no actor ("#1331 merges" is "you merge #1331 (…)" or "the API session merges …"). A step for the user is in the You row too. Say when the user will hear next ("I'll report when PR #603's checks finish").
- **Every ticket in it is named with its summary** ("Naming tickets").
- **A read-only Status answer is the exception** (`run-slice`'s "where are we?"): its own status table is the answer and comes first, as `run-slice` says, without this one.

In a session running `build-epic`, `run-slice`, `run-bug` or `review-epic`, roost's status-table check (a Stop hook) sends a reply that doesn't open with this table, or with a Status table, back once to be rewritten.

### Severity

This section states the rule; the skill running the work applies it: `run-slice` in a slice, `build-epic`, `review-epic`, `release-qa`, `bug-bash` or `run-bug`. A question about what to do with findings mid-slice is `run-slice`'s: load it and decide there, not from this section alone. Every problem a skill finds (a review finding, an exploratory or QA bug, a concern a session reported) gets one severity on this scale: a single number with its one-line reason, not a range or "at least". Pick the most likely; it can change when the fixing session learns more. The labels and definitions are the ones teams use in their trackers:

| Severity | Label | Means |
|---|---|---|
| 0 | `severity:0-critical` | System crash, data loss, or core functionality completely broken; testing cannot continue. |
| 1 | `severity:1-major` | Major feature fails with no workaround, or severe service degradation. |
| 2 | `severity:2-medium` | Functional defect exists, but a temporary or acceptable workaround is available. |
| 3 | `severity:3-low` | Small annoyance, UI/UX glitch, or minor error with little impact on core usage. |
| 4 | `severity:4-trivial` | Typos, misaligned text, or visual styling issues that do not affect functionality. |

A security finding is judged the `triage-ticket` way (is it real, who could exploit it, how bad) and is **severity 0 or 1** when it's real: never lower. Judge it from the finding and the code; don't hold its fix for a separate triage round. The fixing session's test, written first, is what confirms it: a finding the test shows isn't real is closed with that evidence.

With `bugs.file_all` (default `true`), every finding is filed as a bug with its severity label ("Severity" in the tracker adapter), under the epic, with a "relates to" link to the story (a standalone bug's fix links its own ticket instead). Then, without asking the user:
- a severity in `bugs.fix_now_severities` (default `[0, 1, 2]`) is **fixed now**, test-first, by the session that owns the code. Everywhere but the before-release work (in a slice, and in a standalone `run-bug` or `bug-bash`), that's only a finding the work introduced or one that blocks its goal (the bug's, the story's or the epic's); an older one is filed as its own bug, so a fix loop ends: in a slice, for **before release**, fixed in `build-epic`'s before-release work; standalone, as a standalone bug with its severity, to be run on its own. Only the before-release work (`build-epic`'s, `review-epic`, `release-qa`, and `bug-bash` or `run-bug` sent from there) fixes every one now;
- any other severity is **filed and left**: its ticket is where it goes.

Give each finding's decision in those words, "file it, severity 1, fix now" or "file it, severity 4, leave it". When a run can't reach the tracker or the sessions, say so once, in one line, and still give each finding its decision; don't restate the decisions as things that didn't happen ("no bug filed"), which reads as the finding not being filed.

Log each of those choices as a decision in the decisions log (`run-slice`, "Checkpoints: decide, log, review"), with the severity as its reason. With `planning.checkpoints: each`, the team has asked to decide every checkpoint: the severity gives the recommendation, and the user still decides. A finding already filed (search first) gets its severity checked, not a second ticket. A row that changes scope (dropping an acceptance criterion) is still a real stop, whatever its severity.

With `false`, each skill's own rule applies (`run-slice` step 3's recommendation: fix what the slice introduced or what blocks the goal, ticket the rest; `review-epic`'s findings, `run-bug`'s new problems and `release-qa`'s release blockers go to the user), and findings are filed only when they're ticketed.

## When you stop for the user

Every roost skill stops for the user at its checkpoints. Put the exact next step in the stop's You row (in an orchestrator's status table, "The status table" above; otherwise at the end), as a question that names the skill or phase it starts ("**Go ahead with `slice-handoff` for PROJ-2789, then the PROJ-2790 kickoffs?**"), with your recommendation when there's a choice. The user should never have to work out what "keep going" will do.

**A stop for a blocker isn't a checkpoint.** When you stop because something only the user can fix is missing (a session that isn't open, a tool or connection this session doesn't have, a sign-in), say what's missing (the You row's action) and what you'll do once it's there (a Next step), as a statement: "Once both sessions are open, I'll pick up at slice 4." Don't ask whether to go ahead; being asked to do the work was the go-ahead. A decision the skill gives the user is different: if one is open (which artifact to build, where a doc goes), still put it to them, with your recommendation, so they can answer while the blocker is being fixed.

## The signed-in browser

With `tracker.kind: github`, `gh` does everything and no browser is needed for the tracker. Jira steps the MCP can't do (attachments, parent changes, comment edits) use an API token when `JIRA_API_TOKEN` is set, and need no browser (see the Jira adapter notes). Only without the token, or to file Xray tests without the Xray keys, do they use the user's signed-in browser (the Playwright MCP). Every session on the machine shares that one browser, and only one session can use it at a time.

- **"Browser is already in use":** another session holds it. Never kill the browser or its processes; that ends another session's work. Tell the user which step is waiting, and ask them to free it (finish or close the other session's browser work), then retry.
- **Checks that don't need anyone signed in** (opening a local prototype, a page on the local stack) use an isolated browser if one is set up (a second Playwright MCP server started with `--isolated`). If none is, and the shared one is busy, say plainly that the check wasn't done and why. Never present unchecked work as checked.

**A key a skill needs isn't set:** ask the user for the value once, use it for this run, and suggest adding it to the config. Don't invent it.
