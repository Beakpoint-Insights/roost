#!/usr/bin/env python3
"""Watches a slice's sessions, branches and PRs, for run-slice's progress
updates, and prints one line only when something changed. Run it under Claude
Code's Monitor, which turns each line into a notification that wakes the
orchestrator; silence wakes nobody.

Usage:
  watch.py [--repo OWNER/NAME] [--session NAME ...] [--branch BRANCH ...]
           [--pr NUMBER ...] [--interval SECONDS] [--stall-minutes MINUTES]
           [--state FILE]

A branch can be OWNER/NAME:BRANCH and a PR OWNER/NAME#NUMBER, for a slice in
more than one repo; a plain one is in --repo. A session is its name as
`claude agents --json` lists it.

Every --interval seconds (120 at least, the default) it reads
`claude agents --json` once, and makes one `gh` call for each PR and for each
branch no watched PR covers. It prints a line, starting with the local time,
when:
  checks done:  every check on a PR's head reached a final state, and the
                list of checks is the same as at the last poll
  new commit:   a watched branch, or a PR's head, moved
  dirty:        a PR turned DIRTY: it has conflicts with its base
  idle:         a session went from busy to idle
  gone:         a session isn't listed any more
  stall:        every session has been idle, with no new commit and no
                watched PR's checks running, for --stall-minutes (15) or more,
                counted from the latest of the watcher's start, each session's
                transcript, the last commit and the last time checks ran
  rate limited: GitHub's API limit is used up; no gh calls until its reset
  watch error:  a call failed, a repo isn't found, or a branch still isn't on
                GitHub after every session has been idle for --stall-minutes
                (each different error once)

What it finds when it starts is the baseline, and isn't reported. With
--state, the stall clock's start and the last stall reported are kept in FILE,
so a watcher armed again after its Monitor expired goes on counting (delete
FILE when the work it watched is over). It runs until
it's stopped; Python 3, standard library only.
"""
import argparse
import datetime
import glob
import json
import os
import subprocess
import sys
import time
from urllib.parse import quote

MIN_INTERVAL = 120
PR_FIELDS = "headRefName,headRefOid,mergeStateStatus,statusCheckRollup,commits"
PASSED = {"SUCCESS"}
SKIPPED = {"SKIPPED", "NEUTRAL", "STALE"}
NOT_FINAL_STATES = {"PENDING", "EXPECTED"}
# When GitHub says the limit is used up but no resource reads 0 (a secondary
# limit), wait this long before calling again.
SECONDARY_LIMIT_WAIT = 300
UNSEEN = object()


def parse_branch(text, repo):
    """(repo, branch) from BRANCH or OWNER/NAME:BRANCH."""
    if ":" in text:
        repo, text = text.split(":", 1)
    if not repo:
        raise ValueError("branch %s names no repo: give --repo or OWNER/NAME:%s" % (text, text))
    return repo, text


def parse_pr(text, repo):
    """(repo, number) from NUMBER, #NUMBER or OWNER/NAME#NUMBER."""
    if "#" in text:
        head, text = text.rsplit("#", 1)
        repo = head or repo
    if not repo:
        raise ValueError("PR %s names no repo: give --repo or OWNER/NAME#%s" % (text, text))
    return repo, int(text)


def run(argv):
    """(returncode, stdout, stderr) of a command."""
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, "", str(e)
    return p.returncode, p.stdout, p.stderr


def transcript_mtime(session_id, claude_dir=None):
    """When a session's transcript last changed, from any project folder (a
    session in a worktree keeps it under the worktree's folder), or None."""
    claude_dir = claude_dir or os.path.join(os.path.expanduser("~"), ".claude")
    times = []
    for path in glob.glob(os.path.join(claude_dir, "projects", "*", session_id + ".jsonl")):
        try:
            times.append(os.path.getmtime(path))
        except OSError:
            pass
    return max(times) if times else None


def hhmm(ts):
    return datetime.datetime.fromtimestamp(ts).strftime("%H:%M")


def iso_time(text):
    return datetime.datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


def first_line(text):
    lines = [line.strip() for line in (text or "").strip().splitlines() if line.strip()]
    return lines[0] if lines else "failed with no message"


def is_not_found(text):
    text = (text or "").lower()
    return "404" in text or "not found" in text


def is_rate_limit(text):
    text = (text or "").lower()
    return "rate limit" in text or "http 429" in text


class Watcher:
    """Remembers what it saw last, and poll(now) returns the lines to print."""

    def __init__(self, sessions, branches, prs, run=run, transcript_mtime=transcript_mtime,
                 stall_minutes=15, start=None, state_path=None):
        self.sessions = sessions
        self.prs = prs
        self.branches = branches
        self.run = run
        self.transcript_mtime = transcript_mtime
        self.stall_seconds = stall_minutes * 60
        self.start = time.time() if start is None else start
        self.status = {}          # session name -> "busy", "idle" or "gone"
        self.last_busy = {}       # session name -> when last seen busy
        self.idle_seen = {}       # session name -> when first seen idle
        self.idle_since = {}      # session name -> when it went quiet
        self.heads = {}           # (repo, branch) -> (sha, commit time); None if not pushed
        self.pr_state = {}        # (repo, number) -> its last answer, trimmed
        self.checks_done = set()  # (repo, number, sha, check runs) whose final results are known
        self.errors = set()
        self.repos = {}           # repo -> whether it answers
        self.missing = {}         # (repo, branch) -> when first not found
        self.paused_until = 0
        self.stall_reported = None
        self.ci_seen_running = None  # when a watched PR last had checks still running
        self.polls = 0
        # The stall clock's start, and the stall last reported, survive a
        # re-arm when they're kept in a state file.
        self.state_path = state_path
        saved = self._load_state()
        if saved:
            self.start = min(self.start, saved.get("start", self.start))
            self.stall_reported = saved.get("stall_reported")
        self._save_state()

    def _load_state(self):
        if not self.state_path:
            return None
        try:
            with open(self.state_path, encoding="utf-8") as f:
                saved = json.load(f)
            return saved if isinstance(saved, dict) else None
        except (OSError, ValueError):
            return None

    def _save_state(self):
        if not self.state_path:
            return
        try:
            with open(self.state_path, "w", encoding="utf-8") as f:
                json.dump({"start": self.start, "stall_reported": self.stall_reported}, f)
        except OSError:
            pass

    # Each poll

    def poll(self, now):
        lines = []
        self._poll_sessions(now, lines)
        if now >= self.paused_until:
            self._poll_github(now, lines)
        self._check_stall(now, lines)
        self.polls += 1
        return ["%s %s" % (hhmm(now), line) for line in lines]

    def _error(self, lines, text):
        if text not in self.errors:
            self.errors.add(text)
            lines.append("watch error: " + text)

    # Sessions

    def _poll_sessions(self, now, lines):
        if not self.sessions:
            return
        code, out, err = self.run(["claude", "agents", "--json"])
        try:
            listed = {a.get("name"): a for a in json.loads(out)} if code == 0 else None
        except (ValueError, AttributeError, TypeError):
            listed = None
            err = "its output isn't the JSON list expected"
        if listed is None:
            self._error(lines, "claude agents --json: " + first_line(err))
            return
        for name in self.sessions:
            agent = listed.get(name)
            before = self.status.get(name)
            if agent is None:
                if before != "gone":
                    lines.append("gone: %s isn't listed by claude agents%s"
                                 % (name, " any more" if before else ""))
                self.status[name] = "gone"
                continue
            status = "busy" if agent.get("status") == "busy" else "idle"
            self.status[name] = status
            if status == "busy":
                self.last_busy[name] = now
                self.idle_seen.pop(name, None)
                continue
            if before == "busy":
                lines.append("idle: %s went idle (was busy)" % name)
            self.idle_seen.setdefault(name, now)
            mtime = self.transcript_mtime(agent.get("sessionId") or "")
            since = mtime if mtime is not None else self.idle_seen[name]
            self.idle_since[name] = max(since, self.last_busy.get(name, since))

    # GitHub

    def _gh(self, argv, now, lines):
        """stdout of a gh call, or (None, stderr). Pauses gh at a rate limit."""
        code, out, err = self.run(argv)
        if code == 0:
            return out, None
        if is_rate_limit(err):
            self._pause(now, lines)
        return None, err

    def _pause(self, now, lines):
        until = now + SECONDARY_LIMIT_WAIT
        code, out, _ = self.run(["gh", "api", "rate_limit"])
        if code == 0:
            try:
                resources = json.loads(out).get("resources", {})
                resets = [r["reset"] for r in resources.values() if r.get("remaining") == 0]
                if resets:
                    until = max(resets)
            except (ValueError, AttributeError, KeyError, TypeError):
                pass
        self.paused_until = until
        lines.append("rate limited: GitHub's API limit is used up until %s; no gh calls until then" % hhmm(until))

    def _poll_github(self, now, lines):
        covered = set()
        for repo, number in self.prs:
            if now < self.paused_until:
                return
            covered.add((repo, self._poll_pr(repo, number, now, lines)))
        for repo, branch in self.branches:
            if (repo, branch) in covered:
                continue
            if now < self.paused_until:
                return
            self._poll_branch(repo, branch, now, lines)

    def _moved(self, key, head, lines, label):
        before = self.heads.get(key, UNSEEN)
        self.heads[key] = head
        if before is UNSEEN or head is None:
            return
        if before is None or before[0] != head[0]:
            lines.append("new commit: %s (%s) at %s%s" % (key[1], key[0], head[0][:7], label))

    def _poll_pr(self, repo, number, now, lines):
        out, err = self._gh(["gh", "pr", "view", str(number), "--repo", repo, "--json", PR_FIELDS], now, lines)
        if out is None:
            if not is_rate_limit(err):
                self._error(lines, "PR #%d (%s): %s" % (number, repo, first_line(err)))
            state = self.pr_state.get((repo, number))
            return state["branch"] if state else None
        try:
            pr = json.loads(out)
            sha = pr["headRefOid"]
            branch = pr["headRefName"]
            commits = pr.get("commits") or []
            when = iso_time(commits[-1]["committedDate"]) if commits else None
        except (ValueError, KeyError, TypeError, IndexError):
            self._error(lines, "PR #%d (%s): gh's answer isn't what was expected" % (number, repo))
            return None
        checks = pr.get("statusCheckRollup") or []
        names = sorted(self._name(c) for c in checks)
        before = self.pr_state.get((repo, number))
        # Only what the watcher's first poll finds is the baseline. A PR first
        # read later (its first call failed) may have finished checks since.
        first = self.polls == 0
        # GitHub lists a workflow's checks only once it has queued them, so a
        # list that grew since the last poll may still be growing.
        steady = before is not None and before["sha"] == sha and before["names"] == names
        self.pr_state[(repo, number)] = {"branch": branch, "merge": pr.get("mergeStateStatus") or "UNKNOWN",
                                         "sha": sha, "names": names}
        if not all(self._final(c) for c in checks):
            self.ci_seen_running = now
        self._moved((repo, branch), (sha, when), lines, ", PR #%d" % number)
        merge = self.pr_state[(repo, number)]["merge"]
        if merge == "DIRTY" and not first and (before is None or before["merge"] != "DIRTY"):
            lines.append("dirty: PR #%d (%s) has conflicts with its base (mergeStateStatus DIRTY)" % (number, repo))
        # Keyed by each check run, not by the commit, so a re-run's result on
        # the same commit is reported too.
        runs = (repo, number, sha, tuple(sorted(self._run_key(c) for c in checks)))
        if checks and all(self._final(c) for c in checks) and runs not in self.checks_done \
                and (first or steady):
            self.checks_done.add(runs)
            if not first:
                lines.append("checks done: PR #%d (%s) at %s: %s; mergeStateStatus %s"
                             % (number, repo, sha[:7], self._summary(checks),
                                self.pr_state[(repo, number)]["merge"]))
        return branch

    @classmethod
    def _run_key(cls, check):
        return (cls._name(check), check.get("startedAt") or "", check.get("completedAt") or "",
                check.get("conclusion") or check.get("state") or "")

    @staticmethod
    def _name(check):
        return check.get("name") or check.get("context") or "?"

    @staticmethod
    def _final(check):
        if check.get("__typename") == "StatusContext":
            return (check.get("state") or "PENDING") not in NOT_FINAL_STATES
        return check.get("status") == "COMPLETED"

    @staticmethod
    def _summary(checks):
        passed, failed, skipped = 0, [], 0
        for c in checks:
            result = c.get("state") if c.get("__typename") == "StatusContext" else c.get("conclusion")
            if result in PASSED:
                passed += 1
            elif result in SKIPPED:
                skipped += 1
            else:
                failed.append(c.get("name") or c.get("context") or "?")
        parts = ["%d passed" % passed]
        if failed:
            parts.append("%d failed (%s)" % (len(failed), ", ".join(failed)))
        if skipped:
            parts.append("%d skipped" % skipped)
        return ", ".join(parts)

    def _repo_found(self, repo, now, lines):
        """Whether the repo answers, looked up once: a branch that isn't found
        in a repo that is may just not be pushed yet."""
        if repo not in self.repos:
            out, err = self._gh(["gh", "api", "repos/%s" % repo], now, lines)
            if out is None and is_rate_limit(err):
                return False
            self.repos[repo] = out is not None or not is_not_found(err)
            if not self.repos[repo]:
                self._error(lines, "repo %s: %s; check its name" % (repo, first_line(err)))
        return self.repos[repo]

    def _poll_branch(self, repo, branch, now, lines):
        if self.repos.get(repo) is False:
            return
        out, err = self._gh(["gh", "api", "repos/%s/branches/%s" % (repo, quote(branch, safe="/"))], now, lines)
        if out is None:
            if is_not_found(err):
                if not self._repo_found(repo, now, lines):
                    return
                self._moved((repo, branch), None, lines, "")
                # A session at work may push later: only once every session
                # is idle does the stall time start counting.
                if any(self.status.get(name) == "busy" for name in self.sessions):
                    self.missing[(repo, branch)] = now
                since = self.missing.setdefault((repo, branch), now)
                if now - since >= self.stall_seconds:
                    self._error(lines, "branch %s (%s) still isn't on GitHub after %d minutes; check its name"
                                % (branch, repo, self.stall_seconds // 60))
            elif not is_rate_limit(err):
                self._error(lines, "branch %s (%s): %s" % (branch, repo, first_line(err)))
            return
        self.missing.pop((repo, branch), None)
        try:
            commit = json.loads(out)["commit"]
            head = (commit["sha"], iso_time(commit["commit"]["committer"]["date"]))
        except (ValueError, KeyError, TypeError):
            self._error(lines, "branch %s (%s): gh's answer isn't what was expected" % (branch, repo))
            return
        self._moved((repo, branch), head, lines, "")

    # Stall

    def _check_stall(self, now, lines):
        if any(self.status.get(name) == "busy" for name in self.sessions):
            self.stall_reported = None
            return
        if self.sessions and not any(self.status.get(name) == "idle" for name in self.sessions):
            return
        # A session idle while its PR's checks run is waiting, not stuck.
        if self.ci_seen_running == now:
            return
        times = [self.start]
        if self.ci_seen_running is not None:
            times.append(self.ci_seen_running)
        times += [self.idle_since[n] for n in self.sessions if self.status.get(n) == "idle" and n in self.idle_since]
        times += [head[1] for head in self.heads.values() if head and head[1] is not None]
        quiet_since = max(times)
        if now - quiet_since < self.stall_seconds or self.stall_reported == quiet_since:
            return
        self.stall_reported = quiet_since
        self._save_state()
        parts = []
        idle = ["%s idle since %s" % (n, hhmm(self.idle_since[n]))
                for n in self.sessions if self.status.get(n) == "idle" and n in self.idle_since]
        if idle:
            parts.append(", ".join(idle))
        commits = []
        for (repo, branch), head in self.heads.items():
            if head is None:
                commits.append("no commit on %s yet" % branch)
            elif head[1] is not None:
                commits.append("no new commit on %s since %s" % (branch, hhmm(head[1])))
        if commits:
            parts.append(", ".join(commits))
        prs = ["PR #%d mergeStateStatus %s" % (number, self.pr_state[(repo, number)]["merge"])
               for repo, number in self.prs if (repo, number) in self.pr_state]
        if prs:
            parts.append(", ".join(prs))
        lines.append("stall: " + "; ".join(parts))


def parse_args(argv):
    p = argparse.ArgumentParser(description="Print a line when a slice's sessions, branches or PRs change.")
    p.add_argument("--repo", help="OWNER/NAME for branches and PRs that don't name their own")
    p.add_argument("--session", action="append", default=[], help="a session's name, as claude agents lists it")
    p.add_argument("--branch", action="append", default=[], help="BRANCH or OWNER/NAME:BRANCH")
    p.add_argument("--pr", action="append", default=[], help="NUMBER or OWNER/NAME#NUMBER")
    p.add_argument("--interval", type=int, default=MIN_INTERVAL,
                   help="seconds between polls, %d at least (GitHub's API limit is shared)" % MIN_INTERVAL)
    p.add_argument("--stall-minutes", type=int, default=15)
    p.add_argument("--state", help="a JSON file that keeps the stall clock across re-arms")
    args = p.parse_args(argv)
    if args.interval < MIN_INTERVAL:
        p.error("--interval is %d seconds at least: every session shares GitHub's API limit" % MIN_INTERVAL)
    if not (args.session or args.branch or args.pr):
        p.error("give at least one --session, --branch or --pr")
    try:
        args.branch = [parse_branch(b, args.repo) for b in args.branch]
        args.pr = [parse_pr(n, args.repo) for n in args.pr]
    except ValueError as e:
        p.error(str(e))
    return args


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    w = Watcher(args.session, args.branch, args.pr, stall_minutes=args.stall_minutes, state_path=args.state)
    try:
        while True:
            try:
                lines = w.poll(time.time())
            except Exception as e:  # keep watching; say it once
                lines = []
                w._error(lines, "%s: %s" % (type(e).__name__, e))
                lines = ["%s %s" % (hhmm(time.time()), line) for line in lines]
            for line in lines:
                print(line, flush=True)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
