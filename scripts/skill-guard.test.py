#!/usr/bin/env python3
"""Tests the plugin's hooks, hooks/skill_guard.py and hooks/after_compact.py, the
way Claude Code runs them: `python3 -I <hook>` with the hook's input JSON on
stdin. The inputs are in scripts/fixtures/skill-guard/inputs.json, and each
test points the input's transcript_path at one of the small transcripts there.

Run: python3 scripts/skill-guard.test.py
"""
import importlib.util
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUARD = os.path.join(ROOT, "hooks", "skill_guard.py")
AFTER_COMPACT = os.path.join(ROOT, "hooks", "after_compact.py")
FIXTURES = os.path.join(ROOT, "scripts", "fixtures", "skill-guard")

with open(os.path.join(FIXTURES, "inputs.json"), encoding="utf-8") as f:
    INPUTS = json.load(f)

GATED = "transcript-run-slice.jsonl"
NOT_GATED = "transcript-not-orchestrator.jsonl"


def run_hook(script, case, transcript):
    """Runs a hook on input `case` with `transcript` (a fixture name, an absolute
    path, or None for no transcript_path). Returns (exit code, parsed stdout or
    None when it printed nothing, stderr)."""
    data = dict(INPUTS[case])
    data["session_id"] = "test-session"
    data["cwd"] = ROOT
    if transcript is not None:
        data["transcript_path"] = transcript if os.path.isabs(transcript) else os.path.join(FIXTURES, transcript)
    proc = subprocess.run(
        [sys.executable, "-I", script],
        input=json.dumps(data),
        capture_output=True,
        text=True,
        timeout=30,
    )
    out = proc.stdout.strip()
    return proc.returncode, (json.loads(out) if out else None), proc.stderr


class GuardTest(unittest.TestCase):
    def assertPasses(self, case, transcript=GATED):
        code, out, err = run_hook(GUARD, case, transcript)
        self.assertEqual(code, 0, err)
        self.assertIsNone(out, f"{case} should pass silently, got {out}")

    def assertDenies(self, case, transcript=GATED):
        code, out, err = run_hook(GUARD, case, transcript)
        self.assertEqual(code, 0, err)
        self.assertIsNotNone(out, f"{case} should be denied")
        hso = out["hookSpecificOutput"]
        self.assertEqual(hso["hookEventName"], "PreToolUse")
        self.assertEqual(hso["permissionDecision"], "deny")
        return hso["permissionDecisionReason"]

    # Gating: only a session running a roost orchestrator skill is checked.

    def test_not_gated_passes_an_ad_hoc_brief(self):
        self.assertPasses("agent-ad-hoc-review", NOT_GATED)

    def test_missing_transcript_passes(self):
        self.assertPasses("agent-ad-hoc-review", os.path.join(FIXTURES, "no-such-transcript.jsonl"))

    def test_no_transcript_path_passes(self):
        self.assertPasses("agent-ad-hoc-review", None)

    def test_skill_without_the_prefix_gates(self):
        self.assertDenies("agent-ad-hoc-review", "transcript-bare-name.jsonl")

    def test_slash_command_gates(self):
        self.assertDenies("agent-ad-hoc-review", "transcript-slash-command.jsonl")

    def test_bad_input_passes(self):
        proc = subprocess.run([sys.executable, "-I", GUARD], input="not json", capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), "")

    # What passes and what doesn't, in a gated session.

    def test_ad_hoc_review_denies_with_roost_terms(self):
        reason = self.assertDenies("agent-ad-hoc-review")
        self.assertIn("Skill tool", reason)
        self.assertIn("run-slice: backend kickoff for #123", reason)
        self.assertIn("[roost-step: none", reason)

    def test_task_is_checked_like_agent(self):
        reason = self.assertDenies("task-ad-hoc-review")
        self.assertIn("agent brief", reason)
        self.assertPasses("task-run-slice-first-line")

    def test_first_line_starting_with_a_skill_passes(self):
        self.assertPasses("send-run-slice-first-line")

    def test_first_line_with_an_unknown_name_denies(self):
        self.assertDenies("send-unknown-skill-first-line")

    def test_skill_name_on_a_later_line_denies(self):
        self.assertDenies("send-skill-name-later")

    def test_naming_a_real_skill_passes(self):
        self.assertPasses("agent-names-release-qa")

    def test_naming_an_unknown_skill_denies(self):
        self.assertDenies("agent-names-unknown-skill")

    def test_code_review_passes(self):
        self.assertPasses("agent-code-review")

    def test_security_review_passes(self):
        self.assertPasses("send-security-review")

    def test_step_none_with_a_reason_passes(self):
        self.assertPasses("send-step-none-with-reason")

    def test_step_none_without_a_reason_denies(self):
        self.assertDenies("send-step-none-no-reason")

    def test_step_none_with_a_blank_reason_denies(self):
        self.assertDenies("send-step-none-blank-reason")

    def test_send_to_main_passes(self):
        self.assertPasses("send-to-main")

    def test_empty_message_passes(self):
        self.assertPasses("send-empty-message")

    def test_missing_message_passes(self):
        self.assertPasses("send-no-message")

    def test_other_tools_pass(self):
        self.assertPasses("read-file")

    # Bash: only commands that start a Claude session with a prompt.

    def test_bash_bg_with_a_run_slice_heredoc_passes(self):
        self.assertPasses("bash-bg-heredoc-run-slice")

    def test_bash_print_with_a_run_bug_heredoc_passes(self):
        self.assertPasses("bash-print-heredoc-run-bug")

    def test_bash_bg_with_an_ad_hoc_heredoc_denies(self):
        self.assertDenies("bash-bg-heredoc-ad-hoc")

    def test_bash_brief_from_a_file_denies_and_says_use_a_heredoc(self):
        reason = self.assertDenies("bash-bg-cat-file")
        self.assertIn("heredoc", reason)
        self.assertIn("run-slice", reason)

    def test_bash_print_naming_a_skill_passes(self):
        self.assertPasses("bash-print-names-skill")

    def test_bash_ls_passes(self):
        self.assertPasses("bash-ls")

    def test_bash_mentioning_claude_p_in_an_argument_passes(self):
        self.assertPasses("bash-mentions-claude-p")

    def test_bash_claude_without_a_prompt_passes(self):
        self.assertPasses("bash-claude-stop")

    def test_bash_after_a_prefix_word_is_checked(self):
        for case in ("bash-nohup-ad-hoc", "bash-timeout-ad-hoc", "bash-env-ad-hoc"):
            with self.subTest(case=case):
                self.assertDenies(case)

    def test_bash_with_a_line_continuation_is_checked(self):
        self.assertDenies("bash-continuation-ad-hoc")

    def test_bash_with_the_flag_after_the_brief_is_checked(self):
        self.assertDenies("bash-flag-after-brief-ad-hoc")

    def test_bash_in_backticks_is_checked(self):
        self.assertDenies("bash-backtick-ad-hoc")

    # Inside a subagent, the hook gets the parent's transcript; the parent's
    # brief to the subagent was already checked, so the subagent's calls pass.

    def test_subagent_calls_pass(self):
        self.assertPasses("subagent-ad-hoc-agent")

    def test_bare_slash_command_gates(self):
        self.assertDenies("agent-ad-hoc-review", "transcript-bare-slash-command.jsonl")

    def test_slash_command_in_a_text_block_gates(self):
        self.assertDenies("agent-ad-hoc-review", "transcript-slash-command-blocks.jsonl")

    def test_slash_command_quoted_in_tool_output_or_by_claude_does_not_gate(self):
        self.assertPasses("agent-ad-hoc-review", "transcript-tag-in-tool-output.jsonl")


class StartsSessionTest(unittest.TestCase):
    """starts_session reads a flag only from the same `claude` command."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, os.path.join(ROOT, "hooks"))
        spec = importlib.util.spec_from_file_location("skill_guard", GUARD)
        cls.guard = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.guard)

    def test_a_later_commands_flag_is_not_claudes(self):
        for command in (
            "claude agents list --json > /tmp/a.json && mkdir -p /tmp/x",
            "claude agents || mkdir -p /tmp/x",
            "claude agents; mkdir -p /tmp/x",
            "claude agents | grep -p x",
            "claude agents\nmkdir -p /tmp/x",
            "claude logs abc & mkdir -p /tmp/x",
        ):
            with self.subTest(command=command):
                self.assertFalse(self.guard.starts_session(command))

    def test_commands_that_never_start_a_session(self):
        for command in (
            "claude agents -p",
            "claude stop 5b0f6a3e --print",
            "claude attach 5b0f6a3e",
            "claude logs 5b0f6a3e --bg",
            "nohup claude stop abc",
        ):
            with self.subTest(command=command):
                self.assertFalse(self.guard.starts_session(command))

    def test_a_flag_in_a_quoted_brief_is_not_claudes(self):
        self.assertFalse(self.guard.starts_session('claude "$(cat <<\'EOF\'\nrun mkdir -p, then claude --bg\nEOF\n)"'))

    def test_sessions_are_still_caught(self):
        for command in (
            "claude -p 'Review it'",
            "claude --bg --name x \"$(cat <<'EOF'\nReview it.\nEOF\n)\"",
            "claude \"$(cat <<'EOF'\nReview it.\nEOF\n)\" --print",
            "claude 'Review it' 2>&1 --print",
            "cd /x && claude --bg 'Review it'",
            "mkdir -p /tmp/x && claude -p 'Review it'",
            "id=$(claude --bg 'Review it')",
            "out=`claude -p 'Review it'`",
            "claude \\\n  --bg 'Review it'",
        ):
            with self.subTest(command=command):
                self.assertTrue(self.guard.starts_session(command))


class AfterCompactTest(unittest.TestCase):
    def test_gated_compaction_gives_the_reload_context(self):
        code, out, err = run_hook(AFTER_COMPACT, "after-compact", GATED)
        self.assertEqual(code, 0, err)
        hso = out["hookSpecificOutput"]
        self.assertEqual(hso["hookEventName"], "SessionStart")
        text = hso["additionalContext"]
        self.assertIn("compacted", text)
        self.assertIn("Skill tool", text)
        self.assertIn("ad hoc brief", text)
        self.assertIn("team.state_dir", text)

    def test_not_gated_gives_nothing(self):
        code, out, err = run_hook(AFTER_COMPACT, "after-compact", NOT_GATED)
        self.assertEqual(code, 0, err)
        self.assertIsNone(out)

    def test_missing_transcript_gives_nothing(self):
        code, out, err = run_hook(AFTER_COMPACT, "after-compact", None)
        self.assertEqual(code, 0, err)
        self.assertIsNone(out)

    def test_other_session_start_gives_nothing(self):
        code, out, err = run_hook(AFTER_COMPACT, "after-startup", GATED)
        self.assertEqual(code, 0, err)
        self.assertIsNone(out)


class HooksJsonTest(unittest.TestCase):
    def test_registers_both_hooks(self):
        with open(os.path.join(ROOT, "hooks", "hooks.json"), encoding="utf-8") as f:
            hooks = json.load(f)["hooks"]
        pre = hooks["PreToolUse"][0]
        self.assertEqual(pre["matcher"], "Agent|Task|SendMessage|Bash")
        self.assertEqual(pre["hooks"][0]["command"], 'python3 -I "${CLAUDE_PLUGIN_ROOT}/hooks/skill_guard.py"')
        start = hooks["SessionStart"][0]
        self.assertEqual(start["matcher"], "compact")
        self.assertEqual(start["hooks"][0]["command"], 'python3 -I "${CLAUDE_PLUGIN_ROOT}/hooks/after_compact.py"')


if __name__ == "__main__":
    unittest.main()
