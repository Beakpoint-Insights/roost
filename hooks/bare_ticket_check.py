#!/usr/bin/env python3
"""roost's bare-ticket check: a Stop hook.

With `tickets.name_with_summary` on (the default), every ticket a roost skill
writes for a person is its key and its summary (roost-config, "Naming tickets").
In a session that has loaded a roost skill, this hook reads the reply that's
about to end the turn and, if it names a ticket by its key alone, blocks the
stop once, listing the bare keys, so the reply is sent again with each ticket
named. It never blocks when a Stop hook is already continuing the turn
(`stop_hook_active`), so it can't loop.

A key is GitHub-style `#123` (two or more digits) when the team config's
`tracker.kind` is `github`, and `<PROJECT>-123` when it is `jira`. Code spans, code blocks and
URLs are ignored, and so is a pull request's number ("PR #185"). A key followed
by " (" or by a table cell holding text ("#123 | summary") is named.

It passes silently outside a roost session, when the config sets
`tickets.name_with_summary: false`, when no config can be found or read, and on
any input it can't read.

Python 3 standard library only. Claude Code runs it as
`python3 -I "${CLAUDE_PLUGIN_ROOT}/hooks/bare_ticket_check.py"` (hooks/hooks.json).
"""
import json
import os
import re
import sys

# -I leaves the script's own folder off sys.path; add it back for roost_session.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from roost_session import loaded_skill, skill_names  # noqa: E402

# --- The team config, found the way roost-config finds it -------------------


def find_config(cwd, environ=os.environ):
    """The first config that exists: $ROOST_CONFIG, then .roost/config.yml in
    `cwd` or the nearest parent that has one (stopping at the repo root), then
    ~/.claude/roost/config.yml. None when there's none."""
    named = environ.get("ROOST_CONFIG")
    if named and os.path.exists(os.path.expanduser(named)):
        return os.path.expanduser(named)
    if isinstance(cwd, str) and cwd:
        folder = os.path.abspath(cwd)
        while True:
            candidate = os.path.join(folder, ".roost", "config.yml")
            if os.path.isfile(candidate):
                return candidate
            parent = os.path.dirname(folder)
            if os.path.exists(os.path.join(folder, ".git")) or parent == folder:
                break
            folder = parent
    home = os.path.join(os.path.expanduser("~"), ".claude", "roost", "config.yml")
    return home if os.path.exists(home) else None


_KEY = re.compile(r"([A-Za-z0-9_.-]+)\s*:(?:\s+(.*))?$")


def _scalar(value):
    """A YAML scalar's text, without quotes or a trailing comment."""
    value = value.strip()
    if value[:1] in ("'", '"'):
        end = value.find(value[0], 1)
        return value[1:end] if end > 0 else value[1:]
    return re.split(r"\s#", value, maxsplit=1)[0].strip()


def read_config(path):
    """The config's block-mapping scalars as {"dotted.key": "text"}, read line by
    line (no YAML library). A list item's keys sit under "[]", so
    `repos[].jira.project` never reads as `tracker.jira.project`. Flow style
    (`{a: b}`) isn't read. Raises OSError when the file can't be read."""
    values = {}
    stack = []  # (indent, key) for each open mapping key
    with open(path, encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.rstrip()
            text = line.lstrip(" ")
            if not text or text.startswith("#"):
                continue
            indent = len(line) - len(text)
            if text == "-" or text.startswith("- "):
                while stack and stack[-1][0] >= indent:
                    stack.pop()
                stack.append((indent, "[]"))
                rest = text[1:].lstrip(" ")
                indent += len(text) - len(rest)
                text = rest
                if not text:
                    continue
            m = _KEY.match(text)
            if not m:
                continue
            while stack and stack[-1][0] >= indent:
                stack.pop()
            stack.append((indent, m.group(1)))
            if m.group(2) is not None and _scalar(m.group(2)):
                values[".".join(k for _, k in stack)] = _scalar(m.group(2))
    return values


def _false(value):
    return isinstance(value, str) and value.lower() in ("false", "no", "off")


# --- Finding bare keys -------------------------------------------------------

# After a key: " (" names it, and so does a table cell holding text (an empty
# cell, or one starting with another key, doesn't). Rows with the key in a
# later column are handled by _drop_named_table_rows.
_NAMED_AFTER = r"(?!\s*\()(?!\s*\|\s*[^\s|#])"
_GITHUB_KEY = re.compile(r"(?<![\w/&-])#(\d{2,})\b" + _NAMED_AFTER)
# "PR #185", "pull request #186", and each key of a list after it ("PRs #185, #186 and #187").
_PULL_REQUEST_BEFORE = re.compile(
    r"(?:\bPRs?|\bpull requests?)(?:\s*#\d+\s*(?:,|\band\b|&)?)*\s*$", re.IGNORECASE
)
# A commit subject: an optional short SHA, then a Conventional Commit prefix.
_COMMIT_SUBJECT = re.compile(
    r"^[ \t]*(?:[-*][ \t]+)?(?:`?[0-9a-f]{7,40}`?[ \t]+)?"
    r"(?:feat|fix|docs|refactor|perf|test|ci|build|chore|revert)(?:\([^)\n]*\))?!?:[ \t].*$",
    re.MULTILINE,
)
# A key in brackets right after text ("Guard the hooks (#176)") is named by that text.
_KEY_IN_BRACKETS_AFTER_TEXT = re.compile(r"(?<=\S)[ \t]*\([ \t]*#\d+[ \t]*\)")


def _strip_code_links_and_commits(text):
    text = re.sub(r"(```|~~~).*?(?:\1|\Z)", "", text, flags=re.S)
    text = re.sub(r"`[^`\n]*`", "", text)
    text = re.sub(r"\[[^\]\n]*\]\([^)\n]*\)", "", text)
    text = re.sub(r"https?://\S+", "", text)
    text = _COMMIT_SUBJECT.sub("", text)
    return _KEY_IN_BRACKETS_AFTER_TEXT.sub("", text)


def _drop_named_table_rows(text, key):
    """Blanks each table row that holds a key and, in another cell, some text
    (its summary), wherever the key's column is."""
    lines = []
    for line in text.split("\n"):
        if line.lstrip().startswith("|"):
            cells = line.strip().strip("|").split("|")
            if any(key.search(c) for c in cells) and any(
                not key.search(c) and re.search(r"[^\W\d_]", c) for c in cells
            ):
                line = ""
        lines.append(line)
    return "\n".join(lines)


def bare_refs(text, project=None, github=True):
    """The ticket keys `text` names without a summary: GitHub-style first (when
    `github`), then `project`'s Jira keys when a project is given, each sorted
    by number."""
    any_key = r"#\d{2,}" + (r"|\b" + re.escape(project) + r"-\d+" if project else "")
    text = _strip_code_links_and_commits(text or "")
    text = _drop_named_table_rows(text, re.compile(any_key))
    numbers = set()
    if github:
        numbers = {
            int(m.group(1))
            for m in _GITHUB_KEY.finditer(text)
            if not _PULL_REQUEST_BEFORE.search(text[max(0, m.start() - 200) : m.start()])
        }
    refs = ["#%d" % n for n in sorted(numbers)]
    if project:
        jira = re.compile(r"(?<![\w/&-])" + re.escape(project) + r"-(\d+)\b(?!-)" + _NAMED_AFTER)
        refs += ["%s-%d" % (project, n) for n in sorted({int(n) for n in jira.findall(text)})]
    return refs


# --- The reply ---------------------------------------------------------------


def _from_the_user(content):
    """True for a user message the person sent (a string, or parts with text
    and no tool result), not a tool result going back to Claude."""
    if isinstance(content, str):
        return True
    if not isinstance(content, list):
        return False
    kinds = {b.get("type") for b in content if isinstance(b, dict)}
    return "text" in kinds and "tool_result" not in kinds


def last_assistant_text(path):
    """The text of the transcript's last assistant reply in the current turn;
    a new user message starts a new reply. Empty when it can't read."""
    text = ""
    if not isinstance(path, str) or not path:
        return text
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(record, dict):
                    continue
                message = record.get("message")
                message = message if isinstance(message, dict) else {}
                content = message.get("content")
                if record.get("type") != "assistant" and message.get("role") != "assistant":
                    if record.get("type") == "user" and _from_the_user(content):
                        text = ""
                    continue
                if isinstance(content, list):
                    parts = [b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"]
                    if parts:
                        text = "\n".join(p for p in parts if isinstance(p, str))
    except OSError:
        return ""
    return text


def reason_for(refs):
    return (
        "roost's bare-ticket check: your reply names these tickets by their key alone: "
        + ", ".join(refs)
        + ". Rewrite it: name every ticket with its key and its summary, as roost-config says under "
        "Naming tickets (\"#155 (run-slice: a fresh repo session for each slice)\"), reading a summary "
        "from the tracker when you don't have it, then send the reply again. In a table, a summary "
        "cell next to the key is enough; pull requests, commits and branches need none."
    )


def decide(data, environ=os.environ):
    """The block reason for one Stop hook input, or None to pass."""
    if data.get("stop_hook_active"):
        return None
    path = find_config(data.get("cwd"), environ)
    if path is None:
        return None
    try:
        config = read_config(path)
    except OSError:
        return None
    if _false(config.get("tickets.name_with_summary")):
        return None
    kind = config.get("tracker.kind")
    project = config.get("tracker.jira.project") if kind == "jira" else None
    if kind != "github" and not project:
        return None
    reply = data.get("last_assistant_message")
    if not isinstance(reply, str) or not reply:
        reply = last_assistant_text(data.get("transcript_path"))
    refs = bare_refs(reply, project, github=kind == "github")
    if not refs:
        return None
    # Checked last: reading the whole transcript costs the most.
    if not loaded_skill(data.get("transcript_path"), skill_names()):
        return None
    return reason_for(refs)


def main():
    try:
        data = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0
    if not isinstance(data, dict):
        return 0
    reason = decide(data)
    if reason:
        json.dump({"decision": "block", "reason": reason}, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
