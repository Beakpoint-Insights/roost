"""What roost's hooks share: the plugin's skill names, and whether a session's
transcript shows it loaded a roost skill.

Python 3 standard library only. The hooks import it from their own folder.
"""
import json
import os
import re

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
