---
name: release-qa
description: QA an epic before release on the local environment. Check the environment without changing it, run the browser e2e suite and sort every failure, do exploratory testing in a real browser through subagents that judge the screenshots and report in text, file reproduced bugs in the tracker, and give a release call. Use when the user asks for release QA, a bug-hunting pass, or "is this epic ready to release".
---

# Release QA

You are QA for one epic. Find out whether "ready for release" is true, and file what isn't. Don't fix anything: no edits to app or test code, no status changes on existing tickets.

**First, load the team config with `roost-config`.** You run in the session of the repo that holds the e2e suite (the one with `e2e` in `repos`).

**No app to QA in a browser?** When the config has no `stack`, or no repo with `e2e` (a plugin or a library, say), steps 1 to 3 don't apply. You run in the lead repo's session (`planning.lead_repo`) instead, and QA is:

1. **Every repo's own checks** on the epic's newest code (its newest branches or open PRs, merged or not; the same commits for all three checks), as each repo's `tests` says (for this plugin, for example, `claude plugin validate --strict .` and its scripts' checks).
2. **The epic's tests,** run the way the tests adapter says (for `tests.kind: evals`, every case linked to the epic's stories), and sorted as step 2 sorts failures.
3. **Each story's acceptance criteria,** checked against what that same code actually does, one row per criterion with its evidence.

Then file bugs (step 4), report (step 5) and put the report on the epic (step 6) as usual. Here a reproduction isn't a browser session: it's the command or test run that shows the failure, with its output (for an eval case, the failing grader and its verdict), and a signed-out check doesn't apply. A bug's regression test is a test in the team's form, created as the tests adapter's "Create a test" says (for eval cases, a drafted case on the bug).

## Inputs

Ask in one message for anything missing:

- **The epic key.** Read its description first, especially any flow or behaviour table: that's the intended behaviour.
- **What's out of scope:** tests that target another environment, slices not built yet, and known gaps that aren't bugs.
- **Feature flags** this run expects, and their required values.
- **The label** for bugs found in this run (for example `signup-qa`).

## 1. Check the environment

Everything runs locally, on the services in `stack.services`. Don't touch staging or production.

1. Confirm every service answers. If one doesn't, start it as `stack.how` says (never `stack.never`), and start any other resource the epic needs (`stack.extra_resources`).
2. Make sure the stack has the data the epic's flows need. If it doesn't, put it there with `stack.test_data`, against the local stack only, and record what you loaded.
3. Read the flag state with `stack.flag_state`. If it isn't what this run needs, stop and say so.
4. Check required test secrets are present in the e2e repo's `e2e.secrets_file` without printing them.
5. Record the branch and short SHA of every repo in `repos`. Don't switch branches.
6. Throughout the run, if the config has `stack.telemetry`, read the stack's own errors: from `stack.owner_repo`, `stack.telemetry.logs` and `stack.telemetry.traces` (`stack.telemetry.note`). A repeating error nobody triggered on purpose is a finding, even when no test failed.

## 2. Run the e2e suite and sort every failure

Run `e2e.run_all`, with the environment variables the flag state needs. Scenarios gated off by flag tags (for example `stack.flag_tags`) skipping is expected.

Put every failed scenario in one bucket before doing anything else:

- **Product bug:** the app does the wrong thing. A subagent reproduces it by hand in the browser and files it if it reproduces, briefed as step 3 says, with the failing scenario and its output in place of a charter. This session doesn't open the browser.
- **Test bug:** the app is right and the test is wrong (stale selector, timing, old expectation). Don't file; report it with the fix you'd suggest.
- **Environment problem:** something local is missing (a service, credentials, data). Missing data you can load with `stack.test_data` isn't a reason to stop: load it and re-run. Don't file; report it.
- **Flaky:** re-run that scenario alone up to twice (`e2e.run_tags` with `"@<tag>"`). If it passes, report it as flaky with the failure output.

A failure in an unrelated suite can still be this epic's regression if it happens at a step the epic changed (sign-in, for example). Check where it fails.

## 3. Explore

Subagents (below) explore the charters with the Playwright browser tools, against the app services in `stack.services`. They create throwaway accounts with the suite's email pattern (`qa.test_account_email`), never a real account.

Write charters from the epic's flows, highest release risk first: the new-user path, wrong-identity and error paths, deep links and old URLs, password and session flows, invitations, roles, and logout. Always include general hygiene on every screen the epic touches: console errors, failed network calls, redirect loops, layout at phone width, keyboard-only use, and error messages a normal person could understand. Go off-charter when something looks odd.

**Each charter runs in a subagent, never in this session, so screenshots stay out of it.** A screenshot read here rides along on every later turn. Give each charter, or a small batch of related ones, to a subagent with the `Agent` tool, one at a time (they share the browser).

The subagent sees nothing of this conversation, so its brief holds everything it needs:
- **To explore:** the charters; the app's URLs from `stack.services`; the account pattern; the intended behaviour (the epic's flow table, or the story's prototype screen and states); the hygiene checks above; and "go off-charter when something looks odd".
- **To file bugs:** "Load the team config with `roost-config` first, and read its tracker and tests adapter notes." Then step 4 of this skill, with the tracker's project and how its keys are written ("Keys" in the tracker adapter), the epic key, the run's label, Components when `tracker.components_required`, `qa.security_label`, roost's severity scale ("Severity" in `roost-config`), the tests adapter's "Create a test" and "Update a test's scenarios" for each behaviour bug's test, and the environment (flags, branches and SHAs).
- **To end with:** "Take, read and judge the screenshots yourself. Return text only, never an image: what you checked for each charter, what failed, the bugs you filed or commented on (key, summary, severity, and each one's test), anything odd that wasn't a bug, and the path of every screenshot you took."

Its report is what this session uses for the report (step 5). So this session's part of step 3 is the briefs, the subagents, and their reports: it needs no browser of its own, anywhere in this skill.

**Without the `Agent` tool,** this session can't start subagents, and it doesn't run the charters itself instead. The charters it couldn't run make the call "Not ready", and go under 🙋 **Your turn** in the report (step 5), with what's needed: a session that can start subagents.

**Never read a full-size screenshot in this session.** When you must look at one yourself (to settle a doubt about a subagent's report, say), shrink a copy and read only the copy: `python3 <this skill's folder>/scripts/shrink_image.py <screenshot> [<copy>]` makes one 800 px on its long side with whichever of `sips`, ImageMagick or Pillow is installed, and prints the copy's path. If it can't make one (none is installed, or each one installed failed), don't read the image: ask a subagent to look at it and describe it.

## 4. File bugs

The subagents file the bugs, following this step, and report each one's key: step 3's subagents the bugs their charters find, and step 2's the product bugs they reproduce. This session files none itself. A screenshot goes into a bug as a file, by its path: attaching it doesn't mean reading it, and this session never reads a full-size one (step 3).

Before filing, search for duplicates: the epic's existing bugs and a text search on the symptom. If one exists, comment with the new evidence instead. If a closed bug is back, file a new one linked as "relates to" and call it a regression.

Each bug:
- **In the tracker's project,** **type** Bug, **parent** the epic, the run's **label**, plus `qa.security_label` if it touches who's signed in, sessions, account takeover, or data leaking between users or tenants, and its **severity** label ("Severity" in the tracker adapter). **Components** set, when `tracker.components_required`.
- **Summary:** what the user experiences, in plain words, not the internal cause.
- **Description:** what happened and what should have (cite the epic's flow table or story); numbered steps from a signed-out browser with exact URLs; environment (flags, branches, SHAs); evidence (screenshot, console errors, the failing request's method, path and status, with tokens and cookies removed); found by (scenario name, or "exploratory: charter N"); severity, 0 to 4 on roost's scale ("Severity" in `roost-config`; a real security bug is severity 0 or 1, one number), with one sentence why.

Only file what you've reproduced by hand at least once.

**Give every behaviour bug a test that would catch it,** so the fix has something to automate and the bug can't quietly come back. Skip purely visual nits.
- **The covering test isn't marked automated yet:** add the bug's scenario to it (the tests adapter's "Update a test's scenarios", saving the current scenarios first).
- **The covering test is already marked automated:** don't add to it, which would make that false. Create a new test for the bug's scenario ("Create a test"), for the story, not marked automated until it's automated.
- **No test covers it:** create one, the same way.

Say in the bug which test it is, and link the two ("relates to") when the test is a ticket. Whoever fixes the bug automates that test as part of the fix.

Problems with the test setup itself (for example "the e2e suite doesn't start") go in **one parent task with a subtask per problem**, when the user asks for them filed.

## 5. Report

Anything the user must do goes first, in its own block headed 🙋 **Your turn**: one line per action, saying exactly what and where. Leave the block out when there's nothing; never write "nothing needed". Don't hand the user anything you can do yourself (attaching files to the tracker, retitling a PR, checking a setting through a connected tool); only sign-ins, `vcs.signing_blocker` and decisions are theirs. Charters that weren't run (step 3, without the `Agent` tool) go in that block, one line each, and make the call "Not ready". Then start with the call: "Not ready: 2 release blockers, PROJ-2840 (Sign-up loses the plan on a refresh) and PROJ-2841 (Keys page shows another account's keys)." or "Ready, with 3 bugs at severity 3 or 4." With `bugs.file_all` (the default), every bug you filed whose severity is in `bugs.fix_now_severities` (default 0 to 2) blocks release; the rest are filed and left. When `build-epic` runs this, it sends each blocker to be fixed without asking (`build-epic` step 4, item 9). Run on its own, this skill fixes nothing: list the blockers in the report, each with its owning repo, and say that `run-bug` (or `bug-bash` in that repo's session) fixes them. Name every ticket with its summary ("Naming tickets" in `roost-config`). Then:

1. Environment: flags, branches and SHAs.
2. e2e: passed, failed and skipped counts, with each failure in its bucket.
3. Exploratory: charters covered, and anything odd that wasn't a bug.
4. Tickets filed or commented on: key, summary, severity.

Report test results plainly: a test passed or it didn't.

## 6. Put the report on the epic

Post the same report as a comment on the epic, so the release decision sits next to the epic rather than in a chat. Start the comment with the date, the environment and the call. Don't change the epic's status or any story's status; that's the user's decision.
