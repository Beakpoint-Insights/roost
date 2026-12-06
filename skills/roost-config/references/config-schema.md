# roost config schema

A team's config is one YAML file. A machine can override some of its values in `~/.claude/roost/local/<team.name>.yml` (see "Machine overrides" at the end). `examples/config.example.yml` in the roost repo is a complete example to copy. Keys marked *optional* can be left out; the skills then use the default, or skip what depends on them.

## `version`

Always `1`.

## `team`

| Key | Meaning |
|---|---|
| `name` | The team or company name. |
| `product` | The product's name as customers see it. Used in roadmap and prototype wording. |
| `state_dir` | *Optional.* Where orchestrator skills keep state files and update logs. Default `~/.claude/roost/state/<team.name>/`. State files are named by ticket key, so two teams on one machine need different folders: leave this out, or give each team its own. |
| `drafts_dir` | *Optional.* Where drafts for the user (prototypes, prompts) are saved. Default `~/Downloads`. |
| `shell` | *Optional.* The shell commands must paste into, for example `zsh`. Default `zsh`. |

## `tracker`

| Key | Meaning |
|---|---|
| `kind` | `jira`, or `github` for GitHub Issues (see `tracker-github.md`). (`linear` isn't supported yet.) |
| `github.repo` | *For `github`.* The `owner/repo` whose issues are the tracker. |
| `github.issue_types` | *Optional, for `github`.* `true` when the organisation has issue types (Epic, Story, Task, Bug) to use; otherwise the kind is a label. Default `false`. |
| `github.component_prefix` | *Optional, for `github`.* The prefix of the labels that stand for Components. Default `component: `. |
| `jira.site` | *For `jira`.* The Jira site, for example `acme.atlassian.net`. |
| `jira.cloud_id` | *For `jira`.* The site's cloud ID, for the Atlassian MCP tools. |
| `jira.project` | *For `jira`.* The project key, for example `PROJ`. |
| *(environment)* | Not in the config, because they're secrets: `JIRA_EMAIL` and `JIRA_API_TOKEN` let skills change parents, edit comments and upload attachments without a browser; `XRAY_CLIENT_ID` and `XRAY_CLIENT_SECRET` let them read and write Xray tests through its API. |
| `jira.epic_issue_type_id` | *Optional.* The Epic issue type's ID, when creating epics needs it. |
| `statuses.todo` / `in_progress` / `done` | The workflow's status names. With `github`, `todo` is an open issue, `done` a closed one, and the others are labels with these names. |
| `statuses.ready_for_release` | *Optional.* The status for work that's merged and waiting to ship. Leave it out if merged work goes straight to `done`; skills then move tickets to `done` at that point and skip the release-time checks for it. |
| `statuses.wont_do` | *Optional.* The status for a ticket closed without a fix. |
| `components_required` | *Optional.* `true` if every ticket needs Components set. Default `false`. |
| `person_task_label` | *Optional.* The label on a person-owned task: epic work no repo session can do (a PR to another company's repo, a video, a partner conversation). Build and close-out skills leave these to their owner. Default `person-owned`. |

## `tests`

| Key | Meaning |
|---|---|
| `kind` | `xray`: Xray tests in Jira, with Cucumber scenarios. `evals`: eval cases in a plugin's repo, run with `claude plugin eval` (see `tests-evals.md`). `repo-gherkin`: Cucumber scenarios in the repo's own `.feature` files, found by the story's tag and run with each repo's `e2e` commands (see `tests-repo-gherkin.md`); needs a repo with `e2e.scenarios_dir` and `e2e.run_tags`. (`none` isn't supported yet.) |
| `automated_label` | *For `xray`.* The label for a test whose every scenario is automated and passing. Default `automated`. |
| `manual_label` | *Optional, for `xray` and `repo-gherkin`.* The label (with `repo-gherkin`, the tag) for a test that's run by hand on purpose, once, against a real environment, and closes on a recorded run instead of automation (see "Manual tests" in the tests adapter). Leave it out to allow no manual tests. |
| `xray.test_link_type` | *For `xray`.* The link type between a test and its story: `name`, `id`, and the `outward`/`inward` wording. Default `Test` ("tests" / "is tested by"). |
| `evals.repo` | *Optional, for `evals`.* The repo that holds the eval cases. Default `planning.lead_repo`. |
| `evals.dir` | *Optional, for `evals`.* The folder of cases in that repo. Default `evals`. |
| `evals.run` | *Optional, for `evals`.* The command that runs one case, with `{case}`. Default `claude plugin eval . --no-publish --case {case}`. |
| `xray.panel_test_id` | *Optional.* The Xray panel's test id in the Jira issue view, for browser steps. |

## `repos`

A list, one entry per repo a story's work can touch. One entry is fine.

| Key | Meaning |
|---|---|
| `name` | The repo's folder name. A session whose working directory ends in it is that repo's session. |
| `github` | `owner/repo` on GitHub. |
| `role` | A short word for what it holds: `backend`, `frontend`, `mobile`, `infra`, … |
| `session` | What to call its session in messages, for example "API session". Default "`<name>` session". |
| `ide` | *Optional.* Where the session usually runs, for the user's benefit. |
| `order` | The order work goes in within a story. Lower goes first. |
| `depends_on` | *Optional.* Repos whose work this one consumes. Its work waits for theirs. |
| `contract` | *Optional.* How this repo consumes the work of the repos it depends on, as an instruction to its session (for example "regenerate the API client against the running API; never check out the API repo"). |
| `kickoff_title` | The title of this repo's kickoff comment on a story. Default "Kickoff (`<name>`)". |
| `branch_suffix` | Added to the story key for this repo's branch (`PROJ-1234-<suffix>`). Default the `role`. |
| `owns` | What kind of change belongs in this repo, in words, for deciding where work goes. |
| `tests` | The kinds of tests this repo has and where they live, in words. |
| `local_stack` | *Optional.* `false` for a repo that doesn't run on or use the local stack (an infrastructure repo, for example): skills leave the stack's instructions, checks and browser testing out of its work. Default `true`. |
| `review_focus` | *Optional.* What `/code-review` should focus on in this repo, instead of `planning.review_focus` (for example "IAM least privilege, public exposure, state and secrets, destroy or replace in the plan"). |
| `apply_gate` | *Optional.* For a repo whose changes are applied to real resources (OpenTofu, Terraform): `plan` (the command that produces the plan, for example `tofu plan -out=tfplan`), `apply` (the command that applies it), `who` (`user`, the default, or `agent_after_approval`: the session may apply a plan the user approved), and `when` (`before_merge`, the default, or `after_merge`). See "The apply gate" in `roost-config`. |
| `production` | *Optional.* How this repo's changes reach production, for dating release notes (`release-notes`) and confirming a release shipped (`close-out-epic`). One of: a `workflow`, written `{ workflow: <file> }`, for the successful runs of `.github/workflows/<file>` on the default branch or a tag (a change is in production from the first one whose commit contains it); `release`, for the published GitHub release (from the first release whose tag contains the change); or `merge`, when merging to `main` deploys. Without it, `release-notes` says the date wasn't found instead of guessing, and `close-out-epic` confirms production as it would without it. |
| `e2e` | *Optional.* For the repo that holds the browser e2e suite: `run_all`, `run_tags` (with `{tags}`), `scenarios_dir`, `tag_style`, `backend_marker` (how a UI scenario points at a backend test instead), `secrets_file`, `helpers_hint`. With `tests.kind: repo-gherkin`, the tests adapter finds a story's scenarios under `scenarios_dir` and runs them with `run_tags`, so a repo that holds scenarios needs both. |

## `stack`

The local environment the sessions run and test against. *Optional.* Leave it out when there's no local environment to run (a plugin or a library, say): skills then skip starting, checking and browser-testing it, as if every repo had `local_stack: false`.

| Key | Meaning |
|---|---|
| `name` | What it's called, for example "Aspire" or "Docker Compose". |
| `owner_repo` | The repo whose session starts and restarts it. |
| `how` | One sentence on how to run it, given to every session. |
| `never` | *Optional.* Commands not to use instead (for example "yarn dev"). |
| `services` | Each service's `name` and `url`. "The stack answers" means every one returns an HTTP status. |
| `restart_after_api_change` | *Optional.* What to restart after a change a dependent repo needs to see. |
| `extra_resources` | *Optional.* Resources that only start on request, and when they're needed. |
| `test_data` | *Optional.* How to put realistic data into the running stack (a generator, a seed script, a replay), so testing in a browser has something to show. Only ever against the local stack. |
| `flag_state` | *Optional.* A command that prints the running stack's feature-flag state. |
| `flag_tags` | *Optional.* Example e2e tags that gate scenarios by flag state. |
| `telemetry.logs` / `telemetry.traces` / `telemetry.note` | *Optional.* Commands that read the stack's own warnings and traces, with `<service>`. |
| `database.local` | *Optional.* Which database local runs use. |
| `database.apply_migrations` | *Optional.* The command that applies migrations to it. |
| `database.note` | *Optional.* Anything a session would otherwise flag wrongly about it. |

## `vcs`

| Key | Meaning |
|---|---|
| `host` | `github`. |
| `stacking` | `gh-stack`: work goes on stacks of PRs managed with `gh stack` (see the `stacked-prs` skill). `none`: every branch starts from `main` and is its own PR against `main` (see "Without stacking" in `roost-config`). (`graphite` isn't supported yet.) |
| `signed_commits` | `true` if commits must be signed. Never bypass signing. |
| `signing_blocker` | *Optional.* What to tell the user when signing fails, for example "1Password is locked". |
| `signing_errors` | *Optional.* Error text that means signing is blocked on the user. |
| `pr_title` | `conventional` if PR titles must be Conventional Commits. |
| `merge_method` | `squash`, `merge` or `rebase`. |
| `branch_name` | The branch name pattern, with `{key}`. |

## `planning`

| Key | Meaning |
|---|---|
| `lead_repo` | Where the tech lead agent plans. Default the first repo by `order`. |
| `plan_skill` / `execute_skill` | The skills the plan is written and carried out with, for example "superpowers writing-plans". |
| `plans_dir` | Where plans are saved in the lead repo. Default `docs/plans`. |
| `reference_prompt` | *Optional.* A finished tech lead prompt to show how detailed one should be. |
| `services_needing_setup` | *Optional.* Outside services a rollout may need set up (for example "Stripe, WorkOS"). |
| `review_focus` | What `/code-review` should focus on in a slice. |
| `checkpoints` | *Optional.* `log_and_review` (the default): `run-slice`'s checkpoints (step 3's review list, step 5's exploratory bugs, and, under `build-epic`, step 6's "start the next slice?") and `slice-handoff`'s sorting table don't stop for the user. The orchestrator takes the skill's own recommendation for each row, carries it out, and logs it in `<team.state_dir>/<EPIC>-decisions.md` (or `<STORY>-decisions.md` when `run-slice` runs alone) and one **Decisions** comment on the epic. `build-epic` shows the whole log for the user's review before release QA, and the rows added after it before the release call. When `run-slice` runs alone, step 6 is that review: it stops at the end of the slice with the sorting table and every row of the log. Anything reversed is fixed before release. The plan approval, the apply checkpoint, anything that changes product scope or spends money, blockers only the user can clear, and close-out still stop. `each`: every checkpoint stops for the user's decision, and there's no decisions log. |
| `heartbeat_minutes` | *Optional.* How long `run-slice`'s watcher runs before it expires and wakes the orchestrator for one update, when nothing else has ("Progress updates while sessions work"). Default 30, which is also the most: Claude Code's `Monitor` stops a watch at 30 minutes. |
| `sessions` | *Optional.* `fresh_per_slice` (the default): `run-slice` starts a fresh background session in each repo for each slice, named for the story, and stops it after `slice-handoff` (once the next kickoffs are current, or after the last slice); `build-epic` starts its own for planning and the before-release work. `reuse`: the user's open sessions do every slice. |

## `tickets`

*Optional.* How skills write tickets for people.

| Key | Meaning |
|---|---|
| `name_with_summary` | *Optional.* `true` (the default): every ticket a skill writes in text for a person (a status table, a `Next:` line, a checkpoint row, a kickoff, a report, the Carry-over comment, a close-out comment) is its key and its summary, "#155 (run-slice: a fresh repo session for each slice)", never the bare key. In a table, a row with the key and a summary or item column is enough ("Naming tickets" in `roost-config`). `false`: bare keys are allowed. |

## `bugs`

*Optional.* What happens to the problems skills find (review findings, exploratory bugs, QA bugs).

| Key | Meaning |
|---|---|
| `file_all` | *Optional.* `true` (the default): every finding becomes a bug ticket with its severity, under the epic and linked to the story, and the severities in `fix_now_severities` are fixed now without asking ("Severity" in `roost-config`). Each choice is logged as a decision. `false`: each skill's own rule applies: `run-slice` step 3's recommendation (fix what the slice introduced or what blocks the goal; ticket the rest), decided and logged or the user's with `planning.checkpoints: each`; `review-epic`'s findings, `run-bug`'s new problems and `release-qa`'s release blockers go to the user; and findings are filed only when they're ticketed. |
| `fix_now_severities` | *Optional.* The severities fixed now, without asking, when `file_all` is on. Default `[0, 1, 2]`. Within a slice, only the ones the slice introduced or that block the goal; older ones are filed for before release. The rest are filed and left. |

## `deploy`

*Optional.* Leave it out when nothing is deployed (a plugin released as a package, say): skills then skip migration notes, deploy tickets and runbook steps that need it.

| Key | Meaning |
|---|---|
| `migrations_run_on_deploy` | `false` if staging and production don't run migrations on deploy, so every migration needs a deploy note. |
| `migrations_note` | *Optional.* Why, in a few words. |
| `migration_apply` / `migration_verify` | The commands that apply and check migrations in a deployed environment, with `$CONN` read at run time. |
| `secret_read` | How a step reads a secret from the deployed environment. |
| `release_tool` | *Optional.* For example `release-please`. |
| `frontend_host` | *Optional.* For example Vercel. |
| `logs_tool` | *Optional.* Where deployed logs and alerts live. |
| `runbooks.repo` / `dir` / `model` | Where runbooks live, and the one to follow as a model. |
| `runbooks.config_sources` | Where literal deployed values come from. |
| `runbooks.house_rules` | Extra rules for this team's runbooks. |
| `runbooks.never_run_against` | Environments and services no session changes anything in itself: `pair-runbook` never runs a command against them, and other skills hand those steps to the user. |

## `release_notes`

*Optional.* Used by `release-notes`. Without it, the notes are still drafted; the report says what couldn't be checked.

| Key | Meaning |
|---|---|
| `published_url` | *Optional.* The page where the team's published release notes live. `release-notes` fetches it to check a feature isn't already announced. Without it, or when it can't be read, the report says the repeat check wasn't done, and each note's checks say to make sure it isn't already announced. |
| `voice` | *Optional.* A Markdown file holding the team's whole release-notes voice (titles, categories, length, word choice, sign-offs, byline), its path relative to the folder the config file really lives in (through a link, the target's folder). When it's read, it's the only voice `release-notes` follows. Without it, or when it can't be read, `release-notes` uses roost's fallback voice and says so. |

## `design`

*Optional.* Leave it out if there's no design system; `shape-epic` then asks the user what the prototype should follow.

| Key | Meaning |
|---|---|
| `system` | Its name. |
| `url` | Where it lives. |
| `read_with` | The tools that read it. |
| `read_first` | The files to read before building a prototype. |
| `source_of_truth` | Where the real components live in code. |
| `not_ours` | *Optional.* Other design systems in the same account that must not be used. |

## `qa`

*Optional.* Leave it out when there's no app to QA in a browser.

| Key | Meaning |
|---|---|
| `test_account_email` | The pattern for throwaway accounts in exploratory testing. |
| `security_label` | *Optional.* The label for bugs that touch sessions, identity or data between tenants. |

## `roadmap`

*Optional.* Leave it out if epics don't go on a roadmap.

| Key | Meaning |
|---|---|
| `skill` | The skill that puts an epic on the roadmap, for example a team plugin's `add-roadmap-item`. |
| `yes_when` / `no_when` | How to recommend whether an epic goes on it. |

## Machine overrides: `~/.claude/roost/local/<team.name>.yml`

*Optional.* Values that differ on one machine for one team, such as a second development machine with its own database or ports. Same keys as the team config; only the ones that differ. Mappings merge key by key, other values (lists included) replace whole, and `repos` entries match by `name`. Keep it out of the team's repo; it describes one machine.

The file is named after the team (`team.name`), so a machine that works for several teams keeps each team's overrides apart. The older `~/.claude/roost/local.yml` still works when there's no per-team file: it applies when its `team.name` matches the config's, or when it names no team at all, in which case it applies to every team's config on the machine. Give it a `team.name`, or move it to `local/<team.name>.yml`.

```yaml
# ~/.claude/roost/local/Acme.yml
# A second machine with its own Postgres, so it never touches the shared database
stack:
  database:
    local: this machine's own Postgres (Docker container acme-postgres, 172.17.0.1:5432, database acme)
    note: Nothing here uses the shared development database. Migrations and test data stay on this machine.
```
