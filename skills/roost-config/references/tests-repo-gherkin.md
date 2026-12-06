# Test adapter: Gherkin files in the repo

How tests work when `tests.kind` is `repo-gherkin`: a story's tests are Cucumber scenarios in the team's own `.feature` files, found by the story's tag and run with each repo's `e2e` commands. The tracker can be any kind; there's no test ticket. The skills say *what* to do with a story's tests ("read its scenarios", "mark it automated"); the operations below say *how*, with `.feature` files.

## In a prompt

A prompt that must stand alone (the tech lead prompt) introduces the tests as: "The Cucumber scenarios for each story: those in the repo tagged with its key, and the drafts in its `scenarios:` comment, which you commit first, test-first."

## What it needs

At least one repo with `e2e.scenarios_dir` and `e2e.run_tags` (with `{tags}`); `roost-config` stops without one. Every repo that has both holds scenarios: a story's tests are looked for in each, and each runs in its own repo. `e2e.tag_style` says how a key is written as a tag, and `e2e.backend_marker` how a scenario points at a backend test. `tests.automated_label` and `tests.xray` don't apply.

## Operations

| Operation | With Gherkin files in the repo |
|---|---|
| **A story's tests** | The `.feature` files under each repo's `e2e.scenarios_dir` with a scenario carrying the story's tag ("What a test is"), plus any drafted in the story's `scenarios:` comment and not committed yet. |
| **Read a test's scenarios** | The file's scenarios that carry the story's tag, with its `Background:`. |
| **Find a scenario's automation** | Its step definitions, as a run reports them ("Reading a run"): a scenario with no undefined or pending step, and not skipped on purpose, has automation. A scenario with `e2e.backend_marker` points at a backend test, which is its automation. |
| **Run a test** | `e2e.run_tags` with the story's tag, in the file's repo, on the commit under test ("Running a story's scenarios"). Record every run in the story's `scenarios:` comment, whatever its results. |
| **Mark a test automated** | No label or status: post or edit the story's `scenarios:` comment with each test, each scenario's result and the commit ("The `scenarios:` comment"). |
| **Write scenarios** | Cucumber scenarios in the Gherkin style guide in the `live-verified-bdd` skill. `Feature:` and `Background:` are allowed. Every scenario carries the story's tag, on itself or from its `Feature:` line. |
| **Unmark a test** | A test that passed before and fails now: say so in the `scenarios:` comment, with the failing scenario and the commit, and take it off the line of automated tests. A test that gets a new scenario is unmarked the same way until that scenario passes. |
| **Create a test** | Before the code exists, draft it on the story ("Writing scenarios before the code"). When the code runs, write the file ("Writing scenarios for code that runs"). `create-xray-test` isn't used. |
| **Update a test's scenarios** | Edit the file in the PR. Never change a scenario to make it pass; only when the behaviour deliberately changed, and say why. |
| **Split a test** | "Splitting a test": the scenarios that won't be automated leave the file and the suite, and their checks go into the story's acceptance criteria; every other scenario stays. |
| **Retire a test** | "Retiring a test". |
| **Shared setup** | A `Background:` in the file, or step definitions the files share. Never a ticket. |
| **Manual tests** | "Manual tests", when the config has `tests.manual_label`. Without it there are none: a check no scenario can make goes into the story's acceptance criteria, checked on the PR with evidence. Don't suggest turning manual tests on unless the user asks; whether to have them is the team's choice. |

## What a test is

- **A test is one `.feature` file's scenarios that carry the story's tag,** on the scenario or inherited from `Feature:` (Cucumber also applies tags on `Rule:` and `Examples:`). A file can hold scenarios from several stories; each story's test is its own scenarios in it. There's no test ticket and no test key.
- **The tag is always the story's key,** written as the tracker adapter writes a key in a name ("Keys": `@issue-123` with GitHub, `@PROJ-123` with Jira), in the form `e2e.tag_style` gives. If `e2e.tag_style` says "the test's key", read it as the story's: here, tests have no keys.
- **Match the whole tag, never a prefix,** so `@issue-42` never picks up `@issue-420`. Find the candidate files with a whole-tag search (for example `grep -rlE '(^|[[:space:]])@PROJ-1250([[:space:]]|$)' <e2e.scenarios_dir>`); take the story's scenarios from the run, since Cucumber applies inherited tags and matches whole tags itself.
- **Cross-cutting:** a scenario that needs several stories is tagged with the last story it depends on.
- **A bug with no story** (a standalone bug's regression test) is tagged with the bug's key, and its `scenarios:` comment goes on the bug.

## Running a story's scenarios

Run `e2e.run_tags` with `{tags}` set to the story's tag (`@PROJ-1250`), in the repo that holds the files, on the commit under test. When the config has `tests.manual_label`, always leave the manual scenarios out: `{tags}` is `@PROJ-1250 and not @<tests.manual_label>` (for example `and not @manual`), whatever the team's own command does. Run it now; don't rely on CI or an earlier run. Several stories at once: `"@PROJ-1250 or @PROJ-1251"`, or with manual tests on, `"(@PROJ-1250 or @PROJ-1251) and not @manual"`: without the brackets, the exclusion applies only to the last story.

## Reading a run

Cucumber reports each scenario as one of these:

| Cucumber says | The scenario is |
|---|---|
| passed | automated and passing |
| undefined (a step has no definition) or pending (a step is marked pending) | not automated: name the step |
| failed | automated and failing: give the first line of the error |
| ambiguous (two step definitions match a step) | automated and failing: name both definitions |
| skipped, with `e2e.backend_marker` | its backend test's result, run by that test's name in its repo; record the backend test's name with the result |
| skipped because its flag tags don't match the local stack's flag state | couldn't run: name the tag and the actual flag value |
| skipped on purpose, with a reason in a comment (a scenario blocked for now) | not automated: give the reason |
| skipped for any other reason | couldn't run: say why if the output does |

A test is automated and passing only when every one of its scenarios is (for a `e2e.backend_marker` scenario, when its backend test passed). A story's tests are automated when they are in every repo that holds them. Say plainly, for each test, whether it's automated: a test with any scenario that didn't pass isn't, whatever its status is called. Keep the two levels apart: a scenario that failed is "failing" (it has automation), and the test it's in isn't automated yet. Never read a result from the exit code alone. When you report on a story's tests, give each scenario's result in the words of the table above (the same rows as the `scenarios:` comment), not only each test's.

## The `scenarios:` comment

One comment per story, starting `scenarios:`, edited in place, never a second one. Every run goes in it, passing or not: it's the only record of the story's tests, so a run where nothing passed is recorded too. It holds:

- **The drafts,** before they're committed: each file as a heading with its path and repo, and its full text in a code block ("Writing scenarios before the code"). Once a file is committed, its draft leaves the comment; the file is the test.
- **The last run,** one section per repo that holds the story's scenarios: the repo, the commit, the date, and a table with each test (its file), each scenario and its result. Under it, one line saying which tests are automated, and, when the config has `tests.manual_label`, one line for each manual scenario with its manual status (it isn't in the run, so it has no row).

With several repos, a session edits only its own repo's section, and reads the comment again just before editing it.

## Writing scenarios before the code

When an epic is shaped (`shape-epic` phase 5), the code doesn't exist yet, so each test's scenarios are written in full and posted on its story in its `scenarios:` comment: each file's path under the repo's `e2e.scenarios_dir`, and its full `.feature` text, tagged with the story's key. The session that builds the story commits them first, in the story's PR: they should fail (or be undefined) before the change and pass after it, test-first.

## Writing scenarios for code that runs

When a session is in a repo with `e2e.scenarios_dir` (`live-verified-bdd`, a bug fix), it writes the scenarios into a `.feature` file under that folder on its current branch, tagged with the story's key: a new file, or an existing one for the same area. A session in another repo drafts them on the story instead, as above.

## Splitting a test

When the user agrees a split (`verify-slice-tests`), every scenario that will be automated stays in the file. Each scenario that won't be automated is deleted from the file in the story's PR, and its check goes into the story's acceptance criteria, to be checked on the PR with evidence. Add the acceptance criterion first and read it back, then delete the scenario. Never keep a scenario that won't be automated in the file under a tag the runs exclude (`@wip`, `@skip`, `@ignore`): it would look like a test nobody runs. The moved check is an acceptance criterion: don't tag it, and don't call it manual: a manual scenario is decided while shaping, never at a split. The test is automated only once a re-run on the new commit shows its remaining scenarios passing, recorded in the `scenarios:` comment; until then, say it will be, not that it is.

## Retiring a test

Delete its scenarios in a PR that says why, and say so on the story. Retired tests leave every count.

## Manual tests

Some checks are one-off on purpose: run once, by hand, against a real environment, because automating them would cost more than it proves. When the config has `tests.manual_label`, such a check is a manual scenario:

- **Tagged** `@<tests.manual_label>` (on the scenario, or on its `Feature:` line), decided while shaping (`shape-epic` phase 5), never later to get out of automating something.
- **Its Gherkin description says how to run it:** the free text under `Scenario:` (or `Feature:`) gives the environment, the steps or commands, and what passing looks like, and a line `When: after release` if it can only pass after the epic ships. Its steps are for reading; they have no definitions.
- **A file is all manual or all automated.** Flag a file that mixes them, and propose separating them: move its manual scenarios into a file of their own, in the story's PR. Nothing is deleted.
- **Closed by a recorded run, not by automation.** Whoever runs it adds a comment on the story starting `manual run:` with the date, who ran it, the environment, a pass or fail for each scenario, and the evidence. Each manual scenario's status comes from the newest `manual run:` comment that names it: Manual: passed, Manual: failed, or, with no run, Manual: not run yet (say "not run yet, for after release" when its description says `When: after release`). There's no ticket or status: a passing `manual run:` comment is its closing, and a skill told to close a manual test that passed has nothing more to do. Close-out counts one as open until it has that comment.
- **Who runs it:** the session of the repo that owns the story's work runs what it can read-only. Anything that changes a shared or production resource, needs access the session doesn't have, or is in `deploy.runbooks.never_run_against`, goes to the user as an action (in an orchestrator, in the status table's 🙋 **You** row; "The status table" in `roost-config`); the session records the run from their answer.
- **Reporting one that isn't closed:** say what to run and where, what passing looks like (from its description), who runs it, and that it closes on a passing `manual run:` comment on the story.
- **Not automated, ever:** no skill reports a manual scenario as "not automated", proposes splitting it, or writes step definitions for it. It's run once.
- **After release:** one with `When: after release` isn't part of any slice; it's listed with the user as its owner, and the release call doesn't wait for it.
- **The team's own run commands leave the tag out** (`not @manual`), so CI never runs them (`not @<tests.manual_label>`).
