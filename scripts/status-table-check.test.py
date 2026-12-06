#!/usr/bin/env python3
"""Tests the plugin's status-table check, hooks/status_table_check.py, the way
Claude Code runs it: `python3 -I <hook>` with the Stop hook's input JSON on
stdin. The small transcripts it reads are in scripts/fixtures/status-table-check/.

Run: python3 scripts/status-table-check.test.py
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(ROOT, "hooks", "status_table_check.py")
FIXTURES = os.path.join(ROOT, "scripts", "fixtures", "status-table-check")

GATED = "transcript-run-slice.jsonl"
SLASH = "transcript-slash-command.jsonl"
# A roost skill, but not an orchestrator: #184's gate would check it, this one doesn't.
NOT_GATED = "transcript-bug-bash.jsonl"

TABLE = (
    "| | |\n"
    "|---|---|\n"
    "| ✅ **Done** | The API session's kickoff: PR #603, checks pass |\n"
    "| 🔄 **Now** | The Web session: writing the keys table |\n"
    "| ⏭️ **Next** | The Web session opens its PR; I report when its checks finish |\n"
    "| 🙋 **You** | **Nothing to do right now.** |\n"
)

STORY_STATUS = (
    "| Step | State | Evidence |\n"
    "|---|---|---|\n"
    "| Backend kickoff | ✅ Done | #571, checks pass |\n"
    "\n**Next:** finish the frontend kickoff for PROJ-2788 (API key on Get started) in the UI session, then check.\n"
)

EPIC_STATUS = (
    "| Story | Slice | State |\n"
    "|---|---|---|\n"
    "| PROJ-2787 | Free plan at sign-up | ✅ Done |\n"
)


def fixture(name):
    return os.path.join(FIXTURES, name)


# Where the hooks keep their "blocked once" marks during the tests.
MARKS = tempfile.TemporaryDirectory()


def new_session():
    return "test-" + uuid.uuid4().hex


def run_hook(message=None, transcript=GATED, raw=None, **extra):
    """Runs the hook. Returns (exit code, parsed stdout or None, stderr)."""
    if raw is None:
        data = {"session_id": new_session(), "hook_event_name": "Stop", "cwd": tempfile.gettempdir(), "stop_hook_active": False}
        if transcript is not None:
            data["transcript_path"] = transcript if os.path.isabs(transcript) else fixture(transcript)
        if message is not None:
            data["last_assistant_message"] = message
        data.update(extra)
        raw = json.dumps(data)
    env = dict(os.environ, TMPDIR=MARKS.name)
    proc = subprocess.run([sys.executable, "-I", HOOK], input=raw, capture_output=True, text=True, timeout=30, env=env)
    out = proc.stdout.strip()
    return proc.returncode, (json.loads(out) if out else None), proc.stderr


class HookTest(unittest.TestCase):
    def assertPasses(self, *args, **kwargs):
        code, out, err = run_hook(*args, **kwargs)
        self.assertEqual(code, 0, err)
        self.assertIsNone(out, f"should pass silently, got {out}")

    def assertBlocks(self, *args, **kwargs):
        code, out, err = run_hook(*args, **kwargs)
        self.assertEqual(code, 0, err)
        self.assertIsNotNone(out, "should block the stop")
        self.assertEqual(out.get("decision"), "block")
        self.assertIsInstance(out.get("reason"), str)
        return out["reason"]

    # Gated, with the table: passes.

    def test_table_first_passes(self):
        self.assertPasses(TABLE + "\nPROJ-2789 (API keys page): backend done, frontend running.")

    def test_table_with_action_list_passes(self):
        table = TABLE.replace("**Nothing to do right now.**", "1. **Sign in to AWS in the API session.** Run `! aws sso login`.")
        self.assertPasses(table)

    def test_update_heading_then_table_passes(self):
        for heading in ("#### 🟢 13:50 · PROJ-2789 · moving", "## 🙋 YOUR TURN · 13:45 · PROJ-2789", "## ⚠️ STALLED · 13:40 · PROJ-2789"):
            with self.subTest(heading=heading):
                self.assertPasses(heading + "\n" + TABLE)

    def test_continuation_row_passes(self):
        # A second You action on its own row, with an empty label.
        rows = TABLE.replace("**Nothing to do right now.**", "1. **Sign in to AWS.** Run `! aws sso login`.")
        self.assertPasses(rows + "| | 2. **Approve the workflow run on #604.** |\n")
        middle = TABLE.replace("| 🔄 **Now** |", "| | and the API session idles |\n| 🔄 **Now** |")
        self.assertPasses(middle)

    def test_continuation_row_first_blocks(self):
        rows = TABLE.split("\n")
        self.assertBlocks("\n".join(rows[:2] + ["| | stray |"] + rows[2:]))

    def test_label_with_text_after_it_blocks(self):
        self.assertBlocks(TABLE.replace("✅ **Done**", "✅ **Done** (since 13:00)"))

    def test_leading_blank_lines_pass(self):
        self.assertPasses("\n\n" + TABLE)

    def test_table_without_emoji_or_bold_passes(self):
        plain = "| | |\n|---|---|\n| Done | x |\n| Now | y |\n| Next | I check |\n| You | **Nothing to do right now.** |\n"
        self.assertPasses(plain)

    # Gated, without it: blocks once, pointing to the rule.

    def test_no_table_blocks(self):
        reason = self.assertBlocks("The backend kickoff is done. **Next:** I wait for the Web session. You have nothing to do.")
        self.assertIn("status table", reason)
        self.assertIn('roost-config says under "The status table"', reason)
        self.assertIn("Done, Now, Next, You", reason)
        self.assertIn("send the reply again", reason)

    def test_text_before_the_table_blocks(self):
        self.assertBlocks("Here's where we are.\n\n" + TABLE)

    def test_other_heading_before_the_table_blocks(self):
        self.assertBlocks("## Slice update\n" + TABLE)

    def test_rows_out_of_order_block(self):
        rows = TABLE.split("\n")
        swapped = "\n".join(rows[:2] + [rows[3], rows[2]] + rows[4:])
        self.assertBlocks(swapped)

    def test_you_row_missing_blocks(self):
        self.assertBlocks("\n".join(TABLE.split("\n")[:5]) + "\n")

    def test_extra_row_blocks(self):
        self.assertBlocks(TABLE + "| Blockers | none |\n")

    def test_other_table_first_blocks(self):
        self.assertBlocks("| Bug | Status |\n|---|---|\n| PROJ-2822 (Spans crash) | Ready for Release |\n\n" + TABLE)

    # The Status exception.

    def test_story_status_table_passes(self):
        self.assertPasses(STORY_STATUS)

    def test_epic_status_table_passes(self):
        self.assertPasses(EPIC_STATUS + "\n**PROJ-2788 (API key on Get started)**\n\n" + STORY_STATUS)

    # Block once: never when a Stop hook is already continuing the turn.

    def test_stop_hook_active_after_its_own_block_passes(self):
        session = new_session()
        self.assertBlocks("No table here.", session_id=session)
        self.assertPasses("Still no table.", session_id=session, stop_hook_active=True)

    def test_stop_hook_active_after_another_hooks_block_still_checks(self):
        # Another Stop hook (the bare-ticket check) blocked; this one hasn't yet.
        self.assertBlocks("No table here.", session_id=new_session(), stop_hook_active=True)
        self.assertPasses(TABLE, session_id=new_session(), stop_hook_active=True)

    def test_a_new_stop_forgets_the_last_block(self):
        session = new_session()
        self.assertBlocks("No table here.", session_id=session)
        self.assertPasses(TABLE, session_id=session)
        self.assertBlocks("No table here.", session_id=session, stop_hook_active=True)

    def test_stop_hook_active_without_session_passes(self):
        self.assertPasses("No table here.", session_id=None, stop_hook_active=True)

    # Gating: only a session running an orchestrator skill is checked.

    def test_not_gated_passes(self):
        self.assertPasses("No table here.", transcript=NOT_GATED)

    def test_slash_command_gates(self):
        self.assertBlocks("No table here.", transcript=SLASH)

    def test_no_transcript_passes(self):
        self.assertPasses("No table here.", transcript=None)

    def test_missing_transcript_passes(self):
        self.assertPasses("No table here.", transcript=fixture("no-such-transcript.jsonl"))

    def test_bad_input_passes(self):
        for raw in ("not json", "[]", ""):
            with self.subTest(raw=raw):
                self.assertPasses(raw=raw)

    # Reading the reply: last_assistant_message first, then the transcript.

    def test_reads_transcript_without_last_assistant_message(self):
        self.assertBlocks(None, transcript=GATED)

    def test_last_assistant_message_wins_over_transcript(self):
        self.assertPasses(TABLE, transcript=GATED)

    def test_empty_reply_passes(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.jsonl")
            with open(fixture(GATED), encoding="utf-8") as src, open(path, "w", encoding="utf-8") as dst:
                dst.writelines(src.readlines()[:3])
            self.assertPasses(None, transcript=path)

    # Registration.

    def test_registered_as_stop_hook(self):
        with open(os.path.join(ROOT, "hooks", "hooks.json"), encoding="utf-8") as f:
            stop = json.load(f)["hooks"]["Stop"]
        commands = [h["command"] for entry in stop for h in entry["hooks"]]
        self.assertIn('python3 -I "${CLAUDE_PLUGIN_ROOT}/hooks/status_table_check.py"', commands)
        self.assertIn('python3 -I "${CLAUDE_PLUGIN_ROOT}/hooks/bare_ticket_check.py"', commands)


if __name__ == "__main__":
    unittest.main()
