#!/usr/bin/env python3
"""
PreToolUse guard (G8): while private/team/STOP exists, agents stop.

One place to stop everything. Create the file (or run /stop) and:
  - every tool call from an agent is refused, so no agent takes another step;
  - the main session may only read (Read, Glob, Grep) and run the one command that
    removes the STOP file (/go). It cannot start agents, write, edit or run anything else.
Remove the file (or run /go) and everything carries on.

An agent's hook payload carries `agent_id` (started by a chat) or only `agent_type` (started
by itself with `claude -p --agent`); the owner's own session carries neither. That is how the
two are told apart.

Contract: reads the hook payload as JSON on stdin, prints a decision as JSON on stdout,
exits 0. Printing nothing means "no opinion, carry on". Unparseable input while STOP is
on: refused (fail closed); with STOP off: no opinion.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

STOP_REL = Path("private") / "team" / "STOP"
READ_ONLY = {"Read", "Glob", "Grep", "LS"}
# The one shell command the main session may run while stopped: removing the STOP file.
GO_CMD = re.compile(
    r"^\s*rm\s+(-f\s+)?(\"|')?(\$CLAUDE_PROJECT_DIR/|\$\{CLAUDE_PROJECT_DIR\}/|\./)?"
    r"private/team/STOP(\"|')?\s*$"
)


def stop_file(payload: dict) -> Path:
    base = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or "."
    return Path(base) / STOP_REL


def reason(where: Path, extra: str) -> str:
    return (f"STOP is on ({where} exists): the team is halted. {extra} "
            "Only the owner lifts it, with /go or by removing the file.")


def decide(payload: dict, stop_path: Path | None = None) -> str | None:
    path = stop_path or stop_file(payload)
    if not path.exists():
        return None
    tool = payload.get("tool_name", "")
    if payload.get("agent_id") or payload.get("agent_type"):
        return reason(path, "Agents take no further steps: report where you were and end.")
    if tool in READ_ONLY:
        return None
    if tool == "Bash" and GO_CMD.match((payload.get("tool_input") or {}).get("command", "")):
        return None
    return reason(path, f"The main session may only read and run /go; {tool or 'this tool'} is refused.")


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        payload = {}
        if not stop_file(payload).exists():
            return 0
        payload = {"tool_name": "unknown", "agent_id": "unparseable"}
    why = decide(payload)
    if why:
        json.dump(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": why,
                }
            },
            sys.stdout,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
