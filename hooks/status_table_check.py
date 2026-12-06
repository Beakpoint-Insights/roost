#!/usr/bin/env python3
"""roost's status-table check: a Stop hook.

Every reply a roost orchestrator gives the user opens with the status table
(roost-config, "The status table"): four rows, in this order, Done, Now, Next
and You. In a session running a roost orchestrator skill (build-epic,
run-slice, run-bug or review-epic), this hook reads the reply that's about to
end the turn and, if it doesn't open with those rows, blocks the stop once, so
the reply is sent again with the table first. It never blocks when a Stop hook
has already blocked this chain of stops (roost_session's blocked_already), so it
can't loop.

A progress update's heading (🟢 moving, 🙋 YOUR TURN or ⚠️ STALLED) may come
right above the table. A reply that opens with run-slice's Status table (its
`| Step | State | Evidence |` or `| Story | Slice | State |` header) passes:
that table is the answer to "where are we?".

It passes silently outside an orchestrator session, on an empty reply, and on
any input it can't read.

Python 3 standard library only. Claude Code runs it as
`python3 -I "${CLAUDE_PLUGIN_ROOT}/hooks/status_table_check.py"` (hooks/hooks.json).
"""
import json
import os
import re
import sys

# -I leaves the script's own folder off sys.path; add it back for roost_session.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from roost_session import blocked_already, last_assistant_text, remember_block, running_orchestrator  # noqa: E402

HOOK = "status-table-check"

ROWS = ("done", "now", "next", "you")
STATUS_HEADERS = (("step", "state", "evidence"), ("story", "slice", "state"))
_UPDATE_HEADING = re.compile(r"#{2,4}\s*(?:🟢|🙋\s*YOUR TURN|⚠️?\s*STALLED)")
_SEPARATOR = re.compile(r"^\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)*\|?$")


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _label(cell):
    """A row label's words, without emoji, bold or punctuation: "✅ **Done**" is "done"."""
    return " ".join(re.findall(r"[a-z]+", cell.lower()))


def opening_table(text):
    """The table the reply opens with, as a list of rows (each a list of cells),
    after blank lines and at most one progress-update heading. None when the
    reply opens with anything else."""
    lines = (text or "").split("\n")
    i = 0
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i < len(lines) and _UPDATE_HEADING.match(lines[i].strip()):
        i += 1
        while i < len(lines) and not lines[i].strip():
            i += 1
    rows = []
    while i < len(lines) and lines[i].lstrip().startswith("|"):
        if not _SEPARATOR.match(lines[i].strip()):
            rows.append(_cells(lines[i]))
        i += 1
    return rows or None


def opens_with_status_table(text):
    """True when the reply opens with the four rows in order, or with
    run-slice's Status table."""
    rows = opening_table(text)
    if not rows:
        return False
    if tuple(_label(c) for c in rows[0]) in STATUS_HEADERS:
        return True
    if all(not c for c in rows[0]):
        rows = rows[1:]
    labels = []
    for row in rows:
        label = _label(row[0])
        if label:
            labels.append(label)
        elif not labels:
            return False  # A continuation row needs a labelled row above it.
        # An empty label continues the row above (a second You action, say).
    return tuple(labels) == ROWS


REASON = (
    "roost's status-table check: you're running a roost orchestrator skill, and this reply doesn't "
    "open with the status table. Rewrite it as roost-config says under \"The status table\": first a "
    "table with an empty header row and four rows, in this order: Done, Now, Next, You (a progress "
    "update's heading may go above it; a read-only Status answer opens with its own table instead). "
    "Every Next step names who does it, and the You row says **Nothing to do right now.** or lists "
    "the user's actions. Details go below the table. Then send the reply again."
)


def decide(data):
    """The block reason for one Stop hook input, or None to pass."""
    if blocked_already(data, HOOK):
        return None
    reply = data.get("last_assistant_message")
    if not isinstance(reply, str) or not reply.strip():
        reply = last_assistant_text(data.get("transcript_path"))
    if not reply.strip() or opens_with_status_table(reply):
        return None
    # Checked last: reading the whole transcript costs the most.
    if not running_orchestrator(data.get("transcript_path")):
        return None
    return REASON


def main():
    try:
        data = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0
    if not isinstance(data, dict):
        return 0
    reason = decide(data)
    if reason:
        remember_block(data, HOOK)
        json.dump({"decision": "block", "reason": reason}, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
