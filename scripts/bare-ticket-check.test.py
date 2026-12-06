#!/usr/bin/env python3
"""Tests the plugin's bare-ticket check, hooks/bare_ticket_check.py, the way
Claude Code runs it: `python3 -I <hook>` with the Stop hook's input JSON on
stdin. The small transcripts and team configs it reads are in
scripts/fixtures/bare-ticket-check/.

Each hook run gets its own empty HOME and a cwd outside any repo, so no config
on this machine leaks in; a test that wants a config passes ROOST_CONFIG or
writes one where the hook looks.

Run: python3 scripts/bare-ticket-check.test.py
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(ROOT, "hooks", "bare_ticket_check.py")
FIXTURES = os.path.join(ROOT, "scripts", "fixtures", "bare-ticket-check")
EXAMPLE_CONFIG = os.path.join(ROOT, "examples", "config.example.yml")

GATED = "transcript-roost-skill.jsonl"
SLASH = "transcript-slash-command.jsonl"
NOT_GATED = "transcript-not-roost.jsonl"
GITHUB = "config-github.yml"
NAMES_OFF = "config-names-off.yml"
JIRA = "config-jira.yml"


def fixture(name):
    return os.path.join(FIXTURES, name)


def load_hook():
    """The hook as a module, for its helper functions."""
    sys.path.insert(0, os.path.join(ROOT, "hooks"))
    spec = importlib.util.spec_from_file_location("bare_ticket_check", HOOK)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Run:
    """A temporary HOME and cwd for one hook run."""

    def __init__(self):
        self.dir = tempfile.TemporaryDirectory()
        self.home = os.path.join(self.dir.name, "home")
        self.cwd = os.path.join(self.dir.name, "work")
        os.makedirs(self.home)
        os.makedirs(self.cwd)

    def write(self, relpath, text):
        path = os.path.join(self.dir.name, relpath)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def hook(self, message=None, transcript=GATED, config=GITHUB, cwd=None, **extra):
        """Runs the hook. `config` is a fixture name, an absolute path, or None
        to leave ROOST_CONFIG unset. Returns (exit code, parsed stdout or None,
        stderr)."""
        data = {
            "session_id": "test-" + uuid.uuid4().hex,
            "hook_event_name": "Stop",
            "cwd": cwd or self.cwd,
            "stop_hook_active": False,
        }
        if transcript is not None:
            data["transcript_path"] = transcript if os.path.isabs(transcript) else fixture(transcript)
        if message is not None:
            data["last_assistant_message"] = message
        data.update(extra)
        env = {k: v for k, v in os.environ.items() if k != "ROOST_CONFIG"}
        env["HOME"] = self.home
        env["TMPDIR"] = self.dir.name
        if config is not None:
            env["ROOST_CONFIG"] = config if os.path.isabs(config) else fixture(config)
        proc = subprocess.run(
            [sys.executable, "-I", HOOK],
            input=json.dumps(data),
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
        )
        out = proc.stdout.strip()
        return proc.returncode, (json.loads(out) if out else None), proc.stderr

    def close(self):
        self.dir.cleanup()


class HookTest(unittest.TestCase):
    def setUp(self):
        self.run_ = Run()

    def tearDown(self):
        self.run_.close()

    def assertPasses(self, *args, **kwargs):
        code, out, err = self.run_.hook(*args, **kwargs)
        self.assertEqual(code, 0, err)
        self.assertIsNone(out, f"should pass silently, got {out}")

    def assertBlocks(self, *args, **kwargs):
        code, out, err = self.run_.hook(*args, **kwargs)
        self.assertEqual(code, 0, err)
        self.assertIsNotNone(out, "should block the stop")
        self.assertEqual(out.get("decision"), "block")
        self.assertIsInstance(out.get("reason"), str)
        return out["reason"]

    # Blocking, and what the reason says.

    def test_bare_key_blocks_with_roost_reason(self):
        reason = self.assertBlocks("Still open: #176, #177 and #169 (Faster runs).")
        self.assertIn("#176, #177", reason)
        self.assertNotIn("#169", reason)
        self.assertIn("name every ticket with its key and its summary, as roost-config says under Naming tickets", reason)
        self.assertIn("send the reply again", reason)

    def test_named_keys_pass(self):
        self.assertPasses("Still open: #176 (Guard the hooks) and #177 (Reload after compaction).")

    def test_table_row_with_summary_cell_passes(self):
        self.assertPasses("| Ticket | Summary |\n|---|---|\n| #176 | Guard the hooks |\n| #177 | Reload after compaction |")

    def test_table_row_without_summary_blocks(self):
        reason = self.assertBlocks("| Ticket | Status |\n|---|---|\n| #176 |  |")
        self.assertIn("#176", reason)

    def test_code_and_urls_ignored(self):
        self.assertPasses("Run `gh issue view #176`, see https://github.com/x/y/issues/177#issuecomment-1\n```\n#178\n```")

    def test_pull_requests_need_no_summary(self):
        self.assertPasses("Opened PR #185 and pull request #186.")

    # Block once: never when a Stop hook is already continuing the turn.

    def test_stop_hook_active_after_its_own_block_passes(self):
        session = "test-" + uuid.uuid4().hex
        self.assertBlocks("Still open: #176.", session_id=session)
        self.assertPasses("Still open: #176.", session_id=session, stop_hook_active=True)

    def test_stop_hook_active_after_another_hooks_block_still_checks(self):
        # Another Stop hook (the status-table check) blocked; this one hasn't yet.
        self.assertBlocks("Still open: #176.", stop_hook_active=True)
        self.assertPasses("Still open: #176 (Guard the hooks).", stop_hook_active=True)

    def test_a_new_stop_forgets_the_last_block(self):
        session = "test-" + uuid.uuid4().hex
        self.assertBlocks("Still open: #176.", session_id=session)
        self.assertPasses("All done.", session_id=session)
        self.assertBlocks("Still open: #176.", session_id=session, stop_hook_active=True)

    def test_stop_hook_active_without_session_passes(self):
        self.assertPasses("Still open: #176.", session_id=None, stop_hook_active=True)

    # Gating: only a session that loaded a roost skill is checked.

    def test_not_gated_passes(self):
        self.assertPasses("Still open: #176.", transcript=NOT_GATED)

    def test_slash_command_gates(self):
        self.assertBlocks("Still open: #176.", transcript=SLASH)

    def test_no_transcript_passes(self):
        self.assertPasses("Still open: #176.", transcript=None)

    def test_missing_transcript_passes(self):
        self.assertPasses("Still open: #176.", transcript=fixture("no-such-transcript.jsonl"))

    def test_bad_input_passes(self):
        for raw in ("not json", "[]", ""):
            proc = subprocess.run([sys.executable, "-I", HOOK], input=raw, capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(), "")

    # Reading the reply: last_assistant_message first, then the transcript.

    def test_reads_transcript_without_last_assistant_message(self):
        reason = self.assertBlocks(None, transcript=GATED)
        self.assertIn("#176", reason)
        self.assertIn("#177", reason)

    def test_new_user_turn_starts_a_new_reply(self):
        self.assertPasses(None, transcript="transcript-earlier-turn.jsonl")

    def test_last_assistant_message_wins_over_transcript(self):
        self.assertPasses("All done.", transcript=GATED)

    # The config.

    def test_name_with_summary_false_passes(self):
        self.assertPasses("Still open: #176.", config=NAMES_OFF)

    def test_no_config_found_passes(self):
        self.assertPasses("Still open: #176.", config=None)

    def test_missing_roost_config_passes(self):
        self.assertPasses("Still open: #176.", config=fixture("no-such-config.yml"))

    def test_unreadable_config_passes(self):
        self.assertPasses("Still open: #176.", config=FIXTURES)

    def test_config_in_cwd(self):
        self.run_.write("work/.roost/config.yml", open(fixture(NAMES_OFF)).read())
        self.assertPasses("Still open: #176.", config=None)

    def test_config_in_parent_up_to_repo_root(self):
        os.makedirs(os.path.join(self.run_.dir.name, "repo", ".git"))
        self.run_.write("repo/.roost/config.yml", open(fixture(NAMES_OFF)).read())
        sub = os.path.join(self.run_.dir.name, "repo", "pkg", "sub")
        os.makedirs(sub)
        self.assertPasses("Still open: #176.", config=None, cwd=sub)

    def test_config_above_repo_root_not_used(self):
        self.run_.write(".roost/config.yml", open(fixture(NAMES_OFF)).read())
        repo = os.path.join(self.run_.dir.name, "repo")
        os.makedirs(os.path.join(repo, ".git"))
        self.run_.write("home/.claude/roost/config.yml", open(fixture(GITHUB)).read())
        self.assertBlocks("Still open: #176.", config=None, cwd=repo)

    def test_config_in_home(self):
        self.run_.write("home/.claude/roost/config.yml", open(fixture(NAMES_OFF)).read())
        self.assertPasses("Still open: #176.", config=None)

    def test_roost_config_wins_over_cwd(self):
        self.run_.write("work/.roost/config.yml", open(fixture(NAMES_OFF)).read())
        self.assertBlocks("Still open: #176.", config=GITHUB)

    # Jira keys, from tracker.jira.project when tracker.kind is jira.

    def test_jira_bare_key_blocks(self):
        reason = self.assertBlocks("Fixed ACME-12 and ACME-7 (Login page).", config=JIRA)
        self.assertIn("ACME-12", reason)
        self.assertNotIn("ACME-7", reason)

    def test_jira_named_key_passes(self):
        self.assertPasses("Fixed ACME-12 (API key on Get started).", config=JIRA)

    def test_jira_other_project_and_branch_ignored(self):
        self.assertPasses("Branch ACME-12-frontend, and OTHER-5 is another project's.", config=JIRA)

    def test_github_key_not_checked_for_jira_tracker(self):
        self.assertPasses("CI is green on #185.", config=JIRA)
        self.assertPasses("CI is green on #185.", config=EXAMPLE_CONFIG)

    def test_jira_key_not_checked_for_github_tracker(self):
        self.assertPasses("Fixed ACME-12.", config=GITHUB)

    def test_jira_on_the_example_config(self):
        reason = self.assertBlocks("Fixed PROJ-2788.", config=EXAMPLE_CONFIG)
        self.assertIn("PROJ-2788", reason)


class HelperTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hook = load_hook()

    # The maintainer's local script's self-test cases.

    def test_local_script_cases(self):
        bare = self.hook.bare_refs
        self.assertEqual(bare("see #1053 now"), ["#1053"])
        self.assertEqual(bare("#1053 (The Terms) and #264 ([Slice 5] App)"), [])
        self.assertEqual(bare("| #385 | E25: Marketing |"), [])
        self.assertEqual(bare("`#12` and https://x/issues/264#issuecomment-1"), [])
        self.assertEqual(bare("issue-264 and PR#99x"), [])
        self.assertEqual(bare("#1052 and #1053 (Terms)"), ["#1052"])

    # Review findings: forms that already follow the naming rule, or aren't tickets.

    def test_key_in_last_table_column_with_summary_before(self):
        self.assertEqual(self.hook.bare_refs("| Item | Ticket |\n|---|---|\n| Guard the hooks | #176 |"), [])
        self.assertEqual(self.hook.bare_refs("| #176 | #177 |"), ["#176", "#177"])

    def test_status_table_label_is_not_a_summary(self):
        bare = self.hook.bare_refs
        table = "| | |\n|---|---|\n| ✅ **Done** | Fixed #155 |\n| ⏭️ **Next** | you merge #160 |\n| 🙋 **You** | **Nothing to do right now.** |"
        self.assertEqual(bare(table), ["#155", "#160"])
        named = "| | |\n|---|---|\n| ✅ **Done** | Fixed #155 (Fresh sessions) |\n| ⏭️ **Next** | you merge #160 (Status table) |"
        self.assertEqual(bare(named), [])

    def test_markdown_links_left_alone(self):
        self.assertEqual(self.hook.bare_refs("See [#176](https://github.com/o/r/issues/176)."), [])

    def test_commit_subjects_left_alone(self):
        bare = self.hook.bare_refs
        self.assertEqual(bare("9a7a097 fix(#183): ship hooks (#185)"), [])
        self.assertEqual(bare("- feat(#12): add a skill"), [])
        self.assertEqual(bare("Guard the hooks (#176), and #177"), ["#177"])

    def test_lists_of_pull_requests(self):
        self.assertEqual(self.hook.bare_refs("PRs #185, #186 and #187 merged; #190 is open"), ["#190"])

    def test_other_code_fences(self):
        self.assertEqual(self.hook.bare_refs("~~~\nlog #1234\n~~~\nand ```\n#55 never closed"), [])

    def test_user_message_with_parts_starts_a_new_reply(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.jsonl")
            with open(path, "w") as f:
                f.write(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "Old #176"}]}}) + "\n")
                f.write(json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": "see this"}, {"type": "image", "source": {}}]}}) + "\n")
                f.write(json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "x", "content": "ok"}]}}) + "\n")
            self.assertEqual(self.hook.last_assistant_text(path), "")

    def test_registered_as_stop_hook(self):
        with open(os.path.join(ROOT, "hooks", "hooks.json"), encoding="utf-8") as f:
            hooks = json.load(f)["hooks"]
        self.assertEqual(
            hooks["Stop"][0]["hooks"][0]["command"],
            'python3 -I "${CLAUDE_PLUGIN_ROOT}/hooks/bare_ticket_check.py"',
        )

    def test_one_digit_and_duplicates(self):
        self.assertEqual(self.hook.bare_refs("step #1, then #22 and #22 again, then #3"), ["#22"])

    def test_jira_project(self):
        bare = self.hook.bare_refs
        self.assertEqual(bare("PROJ-9 and PROJ-10 (x) and #12", project="PROJ", github=False), ["PROJ-9"])
        self.assertEqual(bare("XPROJ-9 and proj-9", project="PROJ"), [])

    def test_example_config_values(self):
        cfg = self.hook.read_config(EXAMPLE_CONFIG)
        self.assertEqual(cfg.get("tracker.kind"), "jira")
        self.assertEqual(cfg.get("tracker.jira.project"), "PROJ")
        self.assertNotIn("tickets.name_with_summary", cfg)

    def test_nested_and_list_keys_kept_apart(self):
        cfg = self.hook.read_config(fixture(JIRA))
        self.assertEqual(cfg.get("tracker.kind"), "jira")
        self.assertEqual(cfg.get("tracker.jira.project"), "ACME")
        self.assertEqual(cfg.get("tickets.name_with_summary"), "true")


if __name__ == "__main__":
    unittest.main()
