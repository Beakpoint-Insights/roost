#!/usr/bin/env python3
"""roost's post-compaction reminder: a SessionStart hook (matcher `compact`).

In a session running a roost orchestrator skill (see roost_session.py), it adds a
reminder to reload the skills after a compaction, since the conversation now
holds only a summary of them. Everywhere else it prints nothing.

Python 3 standard library only. Claude Code runs it as
`python3 -I "${CLAUDE_PLUGIN_ROOT}/hooks/after_compact.py"` (hooks/hooks.json).
"""
import json
import os
import sys

# -I leaves the script's own folder off sys.path; add it back for skill_guard.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from roost_session import running_orchestrator  # noqa: E402

REMINDER = (
    "roost: this conversation was just compacted, so the roost skills you were following "
    "are now only a summary. Before the next step, reload with the Skill tool the orchestrator "
    "skill you were running (build-epic, run-slice, run-bug or review-epic) and the skill for "
    "the current step, and follow their text, not the summary. Never write an ad hoc brief for "
    "a step a roost skill covers. The run's record is its state file in the folder "
    "`team.state_dir` names (roost-config says where): read it to see where the run stands."
)


def main():
    try:
        data = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0
    if not isinstance(data, dict) or data.get("source", "compact") != "compact":
        return 0
    if not running_orchestrator(data.get("transcript_path")):
        return 0
    json.dump({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": REMINDER}}, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
