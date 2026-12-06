"""What roost's hooks share: the plugin's skill names, whether a session's
transcript shows it loaded a roost skill (or a roost orchestrator skill), and
the reply that ends a turn, read from the transcript.

Python 3 standard library only. The hooks import it from their own folder.
"""
import json
import os
import re
import tempfile

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def skill_names(root=PLUGIN_ROOT):
    """The plugin's skills: each folder in skills/ that has a SKILL.md."""
    folder = os.path.join(root, "skills")
    try:
        entries = os.listdir(folder)
    except OSError:
        return set()
    return {e for e in entries if os.path.isfile(os.path.join(folder, e, "SKILL.md"))}


# How a transcript line shows the session loaded a skill: a Skill tool call (with
# or without the plugin's prefix), or the user typing the slash command, which
# loads the skill without a Skill tool call. Inside a JSON string a quoted Skill
# call has escaped quotes, so the raw pattern can't match one.
_SKILL_CALL = r'"name":"Skill","input":\{"skill":"(?:roost:)?(?:%s)"'
_SLASH_COMMAND = r"<command-name>/(?:roost:)?(?:%s)</command-name>"


def _patterns(names):
    alternatives = "|".join(re.escape(n) for n in sorted(names))
    return re.compile(_SKILL_CALL % alternatives), re.compile(_SLASH_COMMAND % alternatives)


def _typed_by_user(line, slash_command):
    """True when the line is a user entry whose own message (its text, not a
    tool result) has one of the slash command tags."""
    try:
        record = json.loads(line)
    except ValueError:
        return False
    if not isinstance(record, dict) or record.get("type") != "user":
        return False
    message = record.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        texts = [content]
    elif isinstance(content, list):
        texts = [b.get("text") for b in content if isinstance(b, dict) and b.get("type") == "text"]
    else:
        return False
    return any(isinstance(t, str) and slash_command.search(t) for t in texts)


def loaded_skill(transcript_path, names):
    """True when the transcript shows one of the skills `names` was loaded.
    Reads line by line and stops at the first match; False when it can't read
    or `names` is empty."""
    if not names or not isinstance(transcript_path, str) or not transcript_path:
        return False
    skill_call, slash_command = _patterns(names)
    try:
        with open(transcript_path, encoding="utf-8", errors="replace") as f:
            for line in f:
                if '"name":"Skill"' in line and skill_call.search(line):
                    return True
                if "<command-name>/" in line and slash_command.search(line) and _typed_by_user(line, slash_command):
                    return True
    except OSError:
        return False
    return False


# The orchestrator skills: the hooks that hold a long run to roost's way of
# working act only in a session that loaded one of these.
ORCHESTRATORS = ("build-epic", "run-slice", "run-bug", "review-epic")


def running_orchestrator(transcript_path):
    """True when the transcript shows a roost orchestrator skill was loaded."""
    return loaded_skill(transcript_path, ORCHESTRATORS)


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


# --- Blocking a stop once --------------------------------------------------
#
# Claude Code sets stop_hook_active on every stop that follows a Stop hook's
# block, whichever hook blocked. With more than one Stop hook, each hook keeps
# its own "blocked once" mark for the session, so it still checks a rewrite
# another hook asked for, and blocks at most once per chain of rewrites.


def _block_mark(data, hook):
    session = data.get("session_id")
    if not isinstance(session, str) or not session:
        return None
    name = re.sub(r"[^A-Za-z0-9_.-]", "_", session)[:200]
    return os.path.join(tempfile.gettempdir(), "roost-hooks", "%s.%s" % (name, hook))


def blocked_already(data, hook):
    """True when `hook` already blocked this chain of stops, so it must pass.
    A stop without stop_hook_active starts a new chain and clears the mark.
    Without a session id, or when the mark can't be written (so it can't
    loop), any stop_hook_active counts, as before."""
    mark = _block_mark(data, hook)
    if not data.get("stop_hook_active"):
        if mark:
            try:
                os.remove(mark)
            except OSError:
                pass
        return False
    if mark is None or os.path.exists(mark):
        return True
    folder = os.path.dirname(mark)
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        return True
    return not os.access(folder, os.W_OK)


def remember_block(data, hook):
    """Marks that `hook` blocked this chain of stops."""
    mark = _block_mark(data, hook)
    if not mark:
        return
    try:
        os.makedirs(os.path.dirname(mark), exist_ok=True)
        with open(mark, "w", encoding="utf-8"):
            pass
    except OSError:
        pass
