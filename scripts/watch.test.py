#!/usr/bin/env python3
"""Tests skills/run-slice/scripts/watch.py with no network and no sessions: a
fake runner answers its `claude agents --json` and `gh` calls from the recorded
answers in scripts/fixtures/watch/, and the tests move the clock themselves.

Run: python3 scripts/watch.test.py
"""
import contextlib
import datetime
import io
import json
import os
import sys
import tempfile
import time
import unittest

os.environ["TZ"] = "UTC"
time.tzset()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "skills", "run-slice", "scripts", "watch.py")
FIXTURES = os.path.join(ROOT, "scripts", "fixtures", "watch")
sys.path.insert(0, os.path.dirname(SCRIPT))

import watch  # noqa: E402

API = "PROJ-2789 API session"
WEB = "PROJ-2789 Web session"
API_ID = "5b0f6a3e-1111-4c2a-9a10-000000000001"
WEB_ID = "5b0f6a3e-2222-4c2a-9a10-000000000002"


def fixture(name):
    with open(os.path.join(FIXTURES, name), encoding="utf-8") as f:
        return f.read()


def at(hhmm):
    """The test day's time HH:MM, UTC, as a Unix time."""
    h, m = (int(x) for x in hhmm.split(":"))
    return datetime.datetime(2026, 3, 4, h, m, tzinfo=datetime.timezone.utc).timestamp()


class FakeRunner:
    """Answers watch's run(argv) calls from recorded answers.

    `agents` is the fixture `claude agents --json` prints; `prs` maps
    (repo, number) and `branches` maps (repo, branch) to a fixture, or to
    ("error", fixture) for a `gh` failure. Every call is kept in `calls`.
    """

    def __init__(self, agents="agents-busy.json", prs=None, branches=None, rate_limit="rate-limit.json",
                 missing_repos=()):
        self.agents = agents
        self.prs = prs or {}
        self.branches = branches or {}
        self.missing_repos = set(missing_repos)
        self.rate_limit = rate_limit
        self.calls = []

    @staticmethod
    def answer(entry):
        if isinstance(entry, tuple):
            return 1, "", fixture(entry[1])
        return 0, fixture(entry), ""

    def __call__(self, argv):
        self.calls.append(list(argv))
        if argv[:3] == ["claude", "agents", "--json"]:
            if self.agents is None:
                return 1, "", "claude: command not found"
            return 0, fixture(self.agents), ""
        if argv[:3] == ["gh", "pr", "view"]:
            repo = argv[argv.index("--repo") + 1]
            return self.answer(self.prs[(repo, int(argv[3]))])
        if argv[:2] == ["gh", "api"] and argv[2] == "rate_limit":
            return 0, fixture(self.rate_limit), ""
        if argv[:2] == ["gh", "api"] and argv[2].startswith("repos/") and argv[2].count("/") == 2:
            if argv[2][len("repos/"):] in self.missing_repos:
                return self.answer(("error", "gh-repo-not-found.txt"))
            return 0, fixture("repo-acme-web.json"), ""
        if argv[:2] == ["gh", "api"] and argv[2].startswith("repos/"):
            parts = argv[2].split("/")
            repo, branch = "/".join(parts[1:3]), "/".join(parts[4:])
            return self.answer(self.branches[(repo, branch)])
        raise AssertionError("unexpected call: %r" % (argv,))

    def gh_calls(self):
        return [c for c in self.calls if c[0] == "gh"]


def watcher(runner, sessions=(API, WEB), branches=(), prs=(), start="14:00", transcripts=None, state=None):
    transcripts = transcripts or {}
    return watch.Watcher(
        state_path=state,
        sessions=list(sessions),
        branches=[watch.parse_branch(b, "acme/acme-api") for b in branches],
        prs=[watch.parse_pr(p, "acme/acme-api") for p in prs],
        run=runner,
        transcript_mtime=lambda sid: transcripts.get(sid),
        start=at(start),
    )


class Targets(unittest.TestCase):
    def test_plain_targets_use_the_default_repo(self):
        self.assertEqual(watch.parse_branch("PROJ-2789-backend", "acme/acme-api"), ("acme/acme-api", "PROJ-2789-backend"))
        self.assertEqual(watch.parse_pr("603", "acme/acme-api"), ("acme/acme-api", 603))
        self.assertEqual(watch.parse_pr("#603", "acme/acme-api"), ("acme/acme-api", 603))

    def test_qualified_targets_name_their_own_repo(self):
        self.assertEqual(watch.parse_branch("acme/acme-web:PROJ-2789-frontend", "acme/acme-api"),
                         ("acme/acme-web", "PROJ-2789-frontend"))
        self.assertEqual(watch.parse_pr("acme/acme-web#613", None), ("acme/acme-web", 613))

    def test_a_plain_target_without_a_repo_is_an_error(self):
        with self.assertRaises(ValueError):
            watch.parse_branch("PROJ-2789-backend", None)
        with self.assertRaises(ValueError):
            watch.parse_pr("603", None)


class Silence(unittest.TestCase):
    def test_nothing_changed_prints_nothing(self):
        runner = FakeRunner(prs={("acme/acme-api", 603): "pr-603-running.json"},
                            branches={("acme/acme-web", "PROJ-2789-frontend"): "branch-frontend.json"})
        w = watcher(runner, branches=["acme/acme-web:PROJ-2789-frontend"], prs=["603"])
        self.assertEqual(w.poll(at("14:00")), [])
        self.assertEqual(w.poll(at("14:02")), [])
        self.assertEqual(w.poll(at("14:04")), [])

    def test_checks_already_finished_when_armed_print_nothing(self):
        runner = FakeRunner(prs={("acme/acme-api", 603): "pr-603-done.json"})
        w = watcher(runner, prs=["603"])
        self.assertEqual(w.poll(at("14:00")), [])
        self.assertEqual(w.poll(at("14:02")), [])


class Checks(unittest.TestCase):
    def test_checks_reaching_a_final_state_print_one_line(self):
        runner = FakeRunner(prs={("acme/acme-api", 603): "pr-603-running.json"})
        w = watcher(runner, prs=["603"])
        self.assertEqual(w.poll(at("14:00")), [])
        runner.prs[("acme/acme-api", 603)] = "pr-603-done.json"
        self.assertEqual(w.poll(at("14:02")), [], "the list of checks grew since the last poll: wait one more")
        self.assertEqual(w.poll(at("14:04")), [
            "14:04 checks done: PR #603 (acme/acme-api) at a1b2c3d: 3 passed, 1 failed (lint), 1 skipped; mergeStateStatus UNSTABLE"])
        self.assertEqual(w.poll(at("14:06")), [], "the same result isn't reported twice")

    def test_checks_done_waits_for_the_list_to_stop_growing(self):
        runner = FakeRunner(prs={("acme/acme-api", 603): "pr-603-running.json"})
        w = watcher(runner, prs=["603"])
        w.poll(at("14:00"))
        runner.prs[("acme/acme-api", 603)] = "pr-603-new-commit-partial.json"
        self.assertEqual(w.poll(at("14:22")), [
            "14:22 new commit: PROJ-2789-backend (acme/acme-api) at b7c8d9e, PR #603"],
            "one finished check, listed before the others queued, isn't the checks finishing")
        runner.prs[("acme/acme-api", 603)] = "pr-603-new-commit-done.json"
        self.assertEqual(w.poll(at("14:24")), [], "the list grew")
        self.assertEqual(w.poll(at("14:26")), [
            "14:26 checks done: PR #603 (acme/acme-api) at b7c8d9e: 4 passed, 1 skipped; mergeStateStatus CLEAN"])

    def test_a_rerun_on_the_same_commit_is_reported(self):
        runner = FakeRunner(prs={("acme/acme-api", 603): "pr-603-done.json"})
        w = watcher(runner, prs=["603"])
        self.assertEqual(w.poll(at("14:10")), [])
        runner.prs[("acme/acme-api", 603)] = "pr-603-rerun-running.json"
        self.assertEqual(w.poll(at("14:20")), [])
        runner.prs[("acme/acme-api", 603)] = "pr-603-rerun.json"
        self.assertEqual(w.poll(at("14:24")), [
            "14:24 checks done: PR #603 (acme/acme-api) at a1b2c3d: 4 passed, 1 skipped; mergeStateStatus CLEAN"])
        self.assertEqual(w.poll(at("14:26")), [])

    def test_a_rerun_seen_only_when_finished_is_reported(self):
        runner = FakeRunner(prs={("acme/acme-api", 603): "pr-603-done.json"})
        w = watcher(runner, prs=["603"])
        w.poll(at("14:10"))
        runner.prs[("acme/acme-api", 603)] = "pr-603-rerun.json"
        self.assertEqual(w.poll(at("14:24")), [
            "14:24 checks done: PR #603 (acme/acme-api) at a1b2c3d: 4 passed, 1 skipped; mergeStateStatus CLEAN"])

    def test_a_pr_turning_dirty_is_reported_once(self):
        runner = FakeRunner(agents="agents-busy.json", prs={("acme/acme-web", 613): "pr-613-clean.json"})
        w = watcher(runner, prs=["acme/acme-web#613"])
        self.assertEqual(w.poll(at("14:00")), [])
        runner.prs[("acme/acme-web", 613)] = "pr-613-dirty.json"
        self.assertEqual(w.poll(at("14:06")), [
            "14:06 dirty: PR #613 (acme/acme-web) has conflicts with its base (mergeStateStatus DIRTY)"])
        self.assertEqual(w.poll(at("14:08")), [])
        runner.prs[("acme/acme-web", 613)] = "pr-613-clean.json"
        self.assertEqual(w.poll(at("14:10")), [])
        runner.prs[("acme/acme-web", 613)] = "pr-613-dirty.json"
        self.assertEqual(len(w.poll(at("14:12"))), 1, "a new conflict is reported again")

    def test_a_pr_already_dirty_when_armed_is_not_a_change(self):
        runner = FakeRunner(agents="agents-busy.json", prs={("acme/acme-web", 613): "pr-613-dirty.json"})
        w = watcher(runner, prs=["acme/acme-web#613"])
        self.assertEqual(w.poll(at("14:00")), [])
        self.assertEqual(w.poll(at("14:02")), [])

    def test_one_gh_call_per_pr_per_poll(self):
        runner = FakeRunner(prs={("acme/acme-api", 603): "pr-603-running.json"})
        w = watcher(runner, branches=["PROJ-2789-backend"], prs=["603"])
        w.poll(at("14:00"))
        w.poll(at("14:02"))
        self.assertEqual(len(runner.gh_calls()), 2, "the PR's head covers its branch: no separate branch call")


class Commits(unittest.TestCase):
    def test_a_new_commit_on_a_prs_branch(self):
        runner = FakeRunner(prs={("acme/acme-api", 603): "pr-603-running.json"})
        w = watcher(runner, prs=["603"])
        w.poll(at("14:00"))
        runner.prs[("acme/acme-api", 603)] = "pr-603-new-commit.json"
        self.assertEqual(w.poll(at("14:22")), [
            "14:22 new commit: PROJ-2789-backend (acme/acme-api) at b7c8d9e, PR #603"])

    def test_a_new_commit_on_a_branch_without_a_pr(self):
        runner = FakeRunner(branches={("acme/acme-web", "PROJ-2789-frontend"): "branch-frontend.json"})
        w = watcher(runner, branches=["acme/acme-web:PROJ-2789-frontend"])
        self.assertEqual(w.poll(at("14:06")), [])
        runner.branches[("acme/acme-web", "PROJ-2789-frontend")] = "branch-frontend-new-commit.json"
        self.assertEqual(w.poll(at("14:32")), [
            "14:32 new commit: PROJ-2789-frontend (acme/acme-web) at d00dfee"])

    def test_a_branch_that_appears_is_a_new_commit(self):
        runner = FakeRunner(branches={("acme/acme-web", "PROJ-2789-frontend"): ("error", "gh-not-found.txt")})
        w = watcher(runner, branches=["acme/acme-web:PROJ-2789-frontend"])
        self.assertEqual(w.poll(at("14:00")), [], "a branch not pushed yet isn't an error")
        self.assertEqual(w.poll(at("14:02")), [])
        runner.branches[("acme/acme-web", "PROJ-2789-frontend")] = "branch-frontend.json"
        self.assertEqual(w.poll(at("14:06")), [
            "14:06 new commit: PROJ-2789-frontend (acme/acme-web) at c0ffee0"])


class Unresolved(unittest.TestCase):
    def test_a_repo_that_isnt_found_is_a_watch_error_once(self):
        runner = FakeRunner(branches={("acme/acme-wb", "PROJ-2789-frontend"): ("error", "gh-not-found.txt")},
                            missing_repos=["acme/acme-wb"])
        w = watcher(runner, branches=["acme/acme-wb:PROJ-2789-frontend"])
        self.assertEqual(w.poll(at("14:00")), [
            "14:00 watch error: repo acme/acme-wb: gh: Not Found (HTTP 404); check its name"])
        self.assertEqual(w.poll(at("14:02")), [])
        self.assertEqual(w.poll(at("14:30")), [])
        repo_calls = [c for c in runner.gh_calls() if c[2] == "repos/acme/acme-wb"]
        self.assertEqual(len(repo_calls), 1, "the repo is looked up once")

    def test_a_branch_still_missing_after_the_stall_time_is_a_watch_error_once(self):
        runner = FakeRunner(agents="agents-all-idle.json",
                            branches={("acme/acme-web", "PROJ-2789-frontnd"): ("error", "gh-not-found.txt")})
        w = watcher(runner, branches=["acme/acme-web:PROJ-2789-frontnd"], start="14:00")
        errors = lambda lines: [line for line in lines if "watch error" in line]
        self.assertEqual(errors(w.poll(at("14:00"))), [], "a branch not pushed yet isn't an error at first")
        self.assertEqual(errors(w.poll(at("14:14"))), [])
        self.assertEqual(errors(w.poll(at("14:16"))), [
            "14:16 watch error: branch PROJ-2789-frontnd (acme/acme-web) still isn't on GitHub after 15 minutes;"
            " check its name"])
        self.assertEqual(errors(w.poll(at("14:18"))), [])
        repo_calls = [c for c in runner.gh_calls() if c[2] == "repos/acme/acme-web"]
        self.assertEqual(len(repo_calls), 1, "the repo is looked up once")

    def test_a_branch_missing_while_a_session_works_is_not_an_error(self):
        runner = FakeRunner(agents="agents-busy.json",
                            branches={("acme/acme-web", "PROJ-2789-frontend"): ("error", "gh-not-found.txt")})
        w = watcher(runner, branches=["acme/acme-web:PROJ-2789-frontend"], start="14:00")
        self.assertEqual(w.poll(at("14:00")), [])
        self.assertEqual(w.poll(at("14:20")), [], "sessions often work longer than 15 minutes before their first push")
        self.assertEqual(w.poll(at("14:30")), [])
        runner.agents = "agents-all-idle.json"
        errors = lambda lines: [line for line in lines if "watch error" in line]
        self.assertEqual(errors(w.poll(at("14:32"))), [], "the session only just went idle")
        self.assertEqual(errors(w.poll(at("14:44"))), [], "14 minutes since a session was last seen busy")
        self.assertEqual(errors(w.poll(at("14:46"))), [
            "14:46 watch error: branch PROJ-2789-frontend (acme/acme-web) still isn't on GitHub after 15 minutes;"
            " check its name"])


class Sessions(unittest.TestCase):
    def test_busy_to_idle_prints_one_line(self):
        runner = FakeRunner()
        w = watcher(runner)
        self.assertEqual(w.poll(at("14:00")), [])
        runner.agents = "agents-api-idle.json"
        self.assertEqual(w.poll(at("14:02")), ["14:02 idle: PROJ-2789 API session went idle (was busy)"])
        self.assertEqual(w.poll(at("14:04")), [])

    def test_idle_when_armed_is_not_a_change(self):
        runner = FakeRunner(agents="agents-api-idle.json")
        w = watcher(runner)
        self.assertEqual(w.poll(at("14:00")), [])

    def test_a_session_no_longer_listed(self):
        runner = FakeRunner()
        w = watcher(runner)
        w.poll(at("14:00"))
        runner.agents = "agents-web-gone.json"
        self.assertEqual(w.poll(at("14:02")), ["14:02 gone: PROJ-2789 Web session isn't listed by claude agents any more"])
        self.assertEqual(w.poll(at("14:04")), [])

    def test_a_session_never_listed_is_said_once(self):
        runner = FakeRunner(agents="agents-web-gone.json")
        w = watcher(runner)
        self.assertEqual(w.poll(at("14:00")), ["14:00 gone: PROJ-2789 Web session isn't listed by claude agents"])
        self.assertEqual(w.poll(at("14:02")), [])

    def test_claude_agents_failing_is_said_once(self):
        runner = FakeRunner(agents=None)
        w = watcher(runner, sessions=[API])
        self.assertEqual(w.poll(at("14:00")), ["14:00 watch error: claude agents --json: claude: command not found"])
        self.assertEqual(w.poll(at("14:02")), [])


class Stall(unittest.TestCase):
    def stalled(self, **kw):
        runner = FakeRunner(agents="agents-all-idle.json",
                            prs={("acme/acme-web", 613): "pr-613-dirty.json"})
        transcripts = {API_ID: at("14:04"), WEB_ID: at("14:06")}
        return runner, watcher(runner, prs=["acme/acme-web#613"], transcripts=transcripts, **kw)

    def test_all_idle_and_no_commit_for_15_minutes_is_a_stall(self):
        runner, w = self.stalled(start="14:10")
        self.assertEqual(w.poll(at("14:10")), [])
        self.assertEqual(w.poll(at("14:24")), [], "14 minutes since the watcher started")
        self.assertEqual(w.poll(at("14:26")), [
            "14:26 stall: PROJ-2789 API session idle since 14:04, PROJ-2789 Web session idle since 14:06;"
            " no new commit on PROJ-2789-frontend since 14:05; PR #613 mergeStateStatus DIRTY"])
        self.assertEqual(w.poll(at("14:28")), [], "a stall is reported once")

    def test_a_stall_is_measured_from_the_transcripts_and_commits(self):
        runner, w = self.stalled(start="13:00")
        self.assertEqual(w.poll(at("14:20")), [])
        self.assertEqual(w.poll(at("14:22")), [
            "14:22 stall: PROJ-2789 API session idle since 14:04, PROJ-2789 Web session idle since 14:06;"
            " no new commit on PROJ-2789-frontend since 14:05; PR #613 mergeStateStatus DIRTY"])

    def test_checks_still_running_are_not_a_stall(self):
        runner = FakeRunner(agents="agents-all-idle.json", prs={("acme/acme-api", 603): "pr-603-running.json"})
        w = watcher(runner, prs=["603"], start="13:00", transcripts={API_ID: at("14:04"), WEB_ID: at("14:06")})
        self.assertEqual(w.poll(at("14:30")), [])
        self.assertEqual(w.poll(at("14:50")), [], "a session idle while its CI runs is waiting, not stuck")
        runner.prs[("acme/acme-api", 603)] = "pr-603-done.json"
        self.assertEqual(w.poll(at("14:52")), [])
        self.assertEqual(len(w.poll(at("14:54"))), 1, "checks done")
        self.assertEqual(w.poll(at("15:04")), [], "14 minutes since CI was last seen running")
        self.assertTrue(w.poll(at("15:06"))[0].startswith("15:06 stall: "))

    def test_a_busy_session_is_not_a_stall(self):
        runner, w = self.stalled(start="13:00")
        runner.agents = "agents-api-idle.json"
        self.assertEqual(w.poll(at("14:40")), [])
        self.assertEqual(w.poll(at("14:50")), [])

    def test_activity_after_a_stall_lets_the_next_one_be_reported(self):
        runner, w = self.stalled(start="13:00")
        self.assertEqual(len(w.poll(at("14:30"))), 1)
        runner.agents = "agents-busy.json"
        self.assertEqual(w.poll(at("14:32")), [])
        runner.agents = "agents-all-idle.json"
        lines = w.poll(at("14:34"))
        self.assertEqual(lines, ["14:34 idle: PROJ-2789 API session went idle (was busy)",
                                 "14:34 idle: PROJ-2789 Web session went idle (was busy)"])
        self.assertEqual(w.poll(at("14:46")), [], "14 minutes since they were last seen busy")
        self.assertEqual(w.poll(at("14:48")), [
            "14:48 stall: PROJ-2789 API session idle since 14:32, PROJ-2789 Web session idle since 14:32;"
            " no new commit on PROJ-2789-frontend since 14:05; PR #613 mergeStateStatus DIRTY"])

    def test_without_a_transcript_idle_counts_from_when_it_was_seen(self):
        runner = FakeRunner(agents="agents-busy.json")
        w = watcher(runner, sessions=[API], start="14:00")
        w.poll(at("14:00"))
        runner.agents = "agents-api-idle.json"
        w.poll(at("14:10"))
        self.assertEqual(w.poll(at("14:24")), [])
        self.assertEqual(w.poll(at("14:26")), ["14:26 stall: PROJ-2789 API session idle since 14:10"])


class Rearm(unittest.TestCase):
    def test_the_stall_clock_survives_a_rearm(self):
        transcripts = {API_ID: at("13:50"), WEB_ID: at("13:50")}
        with tempfile.TemporaryDirectory() as d:
            state = os.path.join(d, "PROJ-2789-watch.json")
            runner = FakeRunner(agents="agents-all-idle.json")
            first = watcher(runner, start="14:00", transcripts=transcripts, state=state)
            self.assertEqual(first.poll(at("14:00")), [])
            self.assertEqual(first.poll(at("14:08")), [], "a 10-minute heartbeat expires before 15 minutes")
            second = watcher(runner, start="14:10", transcripts=transcripts, state=state)
            self.assertEqual(second.poll(at("14:10")), [])
            self.assertEqual(second.poll(at("14:14")), [])
            self.assertEqual(second.poll(at("14:16")), [
                "14:16 stall: PROJ-2789 API session idle since 13:50, PROJ-2789 Web session idle since 13:50"])
            third = watcher(runner, start="14:20", transcripts=transcripts, state=state)
            self.assertEqual(third.poll(at("14:20")), [], "the same stall isn't reported again after a re-arm")
            self.assertEqual(third.poll(at("14:28")), [])

    def test_without_a_state_file_a_rearm_starts_the_clock_again(self):
        transcripts = {API_ID: at("13:50"), WEB_ID: at("13:50")}
        runner = FakeRunner(agents="agents-all-idle.json")
        second = watcher(runner, start="14:10", transcripts=transcripts)
        self.assertEqual(second.poll(at("14:16")), [])

    def test_a_broken_state_file_is_started_again(self):
        with tempfile.TemporaryDirectory() as d:
            state = os.path.join(d, "PROJ-2789-watch.json")
            with open(state, "w") as f:
                f.write("not json")
            w = watcher(FakeRunner(agents="agents-all-idle.json"), start="14:10", state=state)
            self.assertEqual(w.poll(at("14:10")), [])
            with open(state) as f:
                self.assertEqual(json.load(f)["start"], at("14:10"))


class RateLimit(unittest.TestCase):
    def test_a_rate_limit_pauses_gh_until_the_reset(self):
        runner = FakeRunner(prs={("acme/acme-api", 603): "pr-603-running.json"})
        w = watcher(runner, prs=["603"])
        w.poll(at("14:00"))
        runner.prs[("acme/acme-api", 603)] = ("error", "gh-rate-limited.txt")
        self.assertEqual(w.poll(at("14:02")), [
            "14:02 rate limited: GitHub's API limit is used up until 15:00; no gh calls until then"])
        calls = len(runner.gh_calls())
        self.assertEqual(w.poll(at("14:04")), [])
        self.assertEqual(w.poll(at("14:58")), [])
        self.assertEqual(len(runner.gh_calls()), calls, "no gh call while the limit is used up")
        runner.prs[("acme/acme-api", 603)] = "pr-603-done.json"
        self.assertEqual(w.poll(at("15:00")), [])
        self.assertEqual(w.poll(at("15:02")), [
            "15:02 checks done: PR #603 (acme/acme-api) at a1b2c3d: 3 passed, 1 failed (lint), 1 skipped; mergeStateStatus UNSTABLE"])

    def test_checks_that_finished_during_a_rate_limit_at_arm_time_are_reported(self):
        runner = FakeRunner(prs={("acme/acme-api", 603): ("error", "gh-rate-limited.txt")})
        w = watcher(runner, prs=["603"])
        self.assertEqual(len(w.poll(at("14:00"))), 1, "rate limited")
        runner.prs[("acme/acme-api", 603)] = "pr-603-done.json"
        self.assertEqual(w.poll(at("15:00")), [], "the first read isn't a silent baseline, but the list must hold")
        self.assertEqual(w.poll(at("15:02")), [
            "15:02 checks done: PR #603 (acme/acme-api) at a1b2c3d: 3 passed, 1 failed (lint), 1 skipped; mergeStateStatus UNSTABLE"])

    def test_checks_that_finished_after_a_failed_first_call_are_reported(self):
        runner = FakeRunner(prs={("acme/acme-api", 603): ("error", "gh-not-found.txt")})
        w = watcher(runner, prs=["603"])
        self.assertEqual(len(w.poll(at("14:00"))), 1, "the error")
        runner.prs[("acme/acme-api", 603)] = "pr-603-done.json"
        self.assertEqual(w.poll(at("14:02")), [])
        self.assertEqual(w.poll(at("14:04")), [
            "14:04 checks done: PR #603 (acme/acme-api) at a1b2c3d: 3 passed, 1 failed (lint), 1 skipped; mergeStateStatus UNSTABLE"])

    def test_another_gh_error_is_said_once(self):
        runner = FakeRunner(prs={("acme/acme-api", 999): ("error", "gh-not-found.txt")})
        w = watcher(runner, prs=["999"])
        self.assertEqual(w.poll(at("14:00")), [
            "14:00 watch error: PR #999 (acme/acme-api): gh: Branch not found (HTTP 404)"])
        self.assertEqual(w.poll(at("14:02")), [])


class Transcripts(unittest.TestCase):
    def test_finds_a_transcript_in_any_project_folder(self):
        with tempfile.TemporaryDirectory() as home:
            folder = os.path.join(home, "projects", "-home-dev-src-acme-web--claude-worktrees-PROJ-2789-frontend")
            os.makedirs(folder)
            os.makedirs(os.path.join(home, "projects", "-home-dev-src-acme-web"))
            path = os.path.join(folder, WEB_ID + ".jsonl")
            with open(path, "w") as f:
                f.write("{}\n")
            os.utime(path, (at("14:06"), at("14:06")))
            self.assertEqual(watch.transcript_mtime(WEB_ID, claude_dir=home), at("14:06"))
            self.assertIsNone(watch.transcript_mtime(API_ID, claude_dir=home))


class CommandLine(unittest.TestCase):
    def test_polls_no_faster_than_every_two_minutes(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e:
            watch.parse_args(["--repo", "acme/acme-api", "--session", API, "--interval", "30"])
        self.assertEqual(e.exception.code, 2)
        self.assertEqual(watch.parse_args(["--repo", "acme/acme-api", "--session", API]).interval, 120)

    def test_needs_something_to_watch(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e:
            watch.parse_args(["--repo", "acme/acme-api"])
        self.assertEqual(e.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
