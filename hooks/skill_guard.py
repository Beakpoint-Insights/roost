#!/usr/bin/env python3
"""roost's skill guard: a PreToolUse hook on Agent (Task in older Claude Code),
SendMessage and Bash.

In a session running a roost orchestrator skill (build-epic, run-slice, run-bug
or review-epic), it denies a brief or message that isn't a roost step: one whose
first line doesn't start with a roost skill's name and a colon ("run-slice:
backend kickoff for #123"), that names no `roost:<skill>`, `/code-review` or
`/security-review`, and that isn't marked `[roost-step: none — <reason>]`.
Everywhere else, and on anything it can't read, it passes silently.

Python 3 standard library only. Claude Code runs it as
`python3 -I "${CLAUDE_PLUGIN_ROOT}/hooks/skill_guard.py"` (hooks/hooks.json).
"""
import json
import os
import re
import sys

# -I leaves the script's own folder off sys.path; add it back for roost_session.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from roost_session import ORCHESTRATORS, running_orchestrator, skill_names  # noqa: E402,F401


_FIRST_LINE = re.compile(r"([a-z0-9][a-z0-9-]*):")
_NAMED = re.compile(r"roost:([a-z0-9][a-z0-9-]*)", re.IGNORECASE)
_REVIEW = re.compile(r"/(?:code|security)-review\b")
_STEP_NONE = re.compile(r"\[roost-step:\s*none\b\s*[—–:-]*\s*([^\]]*)\]", re.IGNORECASE)


def names_a_step(text, skills, first_line=True):
    """True when `text` says which roost step it is (see the module docstring).
    With first_line False, only what may appear anywhere counts."""
    if first_line:
        m = _FIRST_LINE.match(text.lstrip().split("\n", 1)[0].lower())
        if m and m.group(1) in skills:
            return True
    if any(m.group(1).lower() in skills for m in _NAMED.finditer(text)):
        return True
    if _REVIEW.search(text):
        return True
    return any(m.group(1).strip() for m in _STEP_NONE.finditer(text))


# A command word `claude`: at the start, or after ;, &, |, (, a backtick or a
# newline, with any VAR=value or wrapper (nohup, env, command, exec, time,
# timeout N, sudo) before it, and maybe a path.
_CLAUDE_WORD = re.compile(
    r"(?:^|[;&|(`\n])\s*"
    r"(?:(?:\w+=\S*|nohup|env|command|exec|time|sudo|timeout(?:\s+-\S+)*\s+\S+)\s+)*"
    r"(?:\S*/)?claude(?=\s|$)"
)
# Anywhere in the same command after it (a flag may follow the brief): --bg, -p or --print.
_SESSION_FLAG = re.compile(r"(?<!\S)(?:--bg|-p|--print)(?=\s|$)")
# Subcommands that never start a session, whatever flags follow.
_NO_SESSION = {"agents", "stop", "attach", "logs"}


def _own_words(command, start):
    """The words of the simple command that starts at `start`, with quoted text
    and $(...) left out, up to the first unquoted ;, &, |, newline, ) or
    backtick (a redirect such as 2>&1 isn't a separator)."""
    out = []
    i, n = start, len(command)
    quote, depth = None, 0
    while i < n:
        c = command[i]
        if quote == "'":
            quote = None if c == "'" else quote
        elif c == "\\":
            i += 1
        elif depth:
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
            elif c == "'":
                end = command.find("'", i + 1)
                i = n if end < 0 else end
        elif c == "$" and command[i + 1 : i + 2] == "(":
            depth = 1
            i += 1
        elif quote == '"':
            quote = None if c == '"' else quote
        elif c in "'\"":
            quote = c
        elif c == "&" and out and out[-1] in "<>":
            out.append(c)
        elif c in ";&|\n)`":
            break
        else:
            out.append(c)
        i += 1
    return "".join(out)


def starts_session(command):
    """True when the command starts a Claude session with a prompt: a `claude`
    command (not agents, stop, attach or logs) with --bg, -p or --print among
    its own words."""
    command = _HEREDOC.sub("", command.replace("\\\n", " "))
    for m in _CLAUDE_WORD.finditer(command):
        words = _own_words(command, m.end())
        first = words.split(None, 1)[:1]
        if first and first[0] in _NO_SESSION:
            continue
        if _SESSION_FLAG.search(words):
            return True
    return False

_HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1[^\n]*\n(.*?)\n[ \t]*\2[ \t]*(?=\n|$)", re.DOTALL)


def bash_verdict(command, skills):
    """None to pass, or 'deny' / 'no-brief' for a command that starts a Claude
    session with a brief that isn't a roost step, or whose brief isn't visible."""
    if not starts_session(command):
        return None
    bodies = [m.group(3) for m in _HEREDOC.finditer(command)]
    if any(names_a_step(b, skills) for b in bodies):
        return None
    if names_a_step(command, skills, first_line=False):
        return None
    return "deny" if bodies else "no-brief"


STEP_HELP = (
    "Reload the skill for this step with the Skill tool and follow its step: the "
    'first line must start with that skill\'s name and a colon (for example "run-slice: '
    'backend kickoff for #123"). For a message that isn\'t a roost step, add '
    '"[roost-step: none — <reason>]".'
)


def reason_for(tool, verdict):
    if verdict == "no-brief":
        return (
            "roost skill guard: this command starts a Claude session, but its brief isn't "
            "visible in the command. Pass the brief inline in a quoted heredoc "
            "(\"$(cat <<'EOF' ... EOF)\"), as run-slice step 0 shows. " + STEP_HELP
        )
    what = {"Agent": "agent brief", "Task": "agent brief", "SendMessage": "message", "Bash": "session's brief"}.get(tool, "text")
    return (
        f"roost skill guard: you're running a roost orchestrator skill, and this {what} "
        "doesn't say which roost step it is. " + STEP_HELP
    )


def decide(data, skills=None):
    """The deny reason for one PreToolUse input, or None to pass."""
    tool = data.get("tool_name")
    tool_input = data.get("tool_input")
    if not isinstance(tool_input, dict) or tool not in ("Agent", "Task", "SendMessage", "Bash"):
        return None
    # Inside a subagent (agent_id is set only there), pass: the parent's brief
    # to it was already checked, and its own calls aren't roost steps, even
    # when its transcript_path leads back to the orchestrator's skill.
    if data.get("agent_id"):
        return None
    if tool == "SendMessage":
        message = tool_input.get("message")
        if tool_input.get("to") == "main" or not isinstance(message, str) or not message.strip():
            return None
    if tool == "Bash" and not isinstance(tool_input.get("command"), str):
        return None
    if tool in ("Agent", "Task") and not isinstance(tool_input.get("prompt"), str):
        return None
    if tool == "Bash" and not starts_session(tool_input["command"]):
        return None
    if not running_orchestrator(data.get("transcript_path")):
        return None
    skills = skill_names() if skills is None else skills
    if tool == "Bash":
        verdict = bash_verdict(tool_input["command"], skills)
    else:
        text = tool_input["message"] if tool == "SendMessage" else tool_input["prompt"]
        verdict = None if names_a_step(text, skills) else "deny"
    return reason_for(tool, verdict) if verdict else None


def main():
    try:
        data = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0
    if not isinstance(data, dict):
        return 0
    reason = decide(data)
    if reason:
        json.dump(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            },
            sys.stdout,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
