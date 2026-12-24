#!/usr/bin/env python3
"""
Run log hook (G17): lines in private/team/runs.jsonl for every agent run.

- PreToolUse on the Agent tool: {"event": "agent_start", "agent_type", "task"} (the task
  description and agent type the run is started with).
- SubagentStop: {"event": "subagent_stop", "agent_type", "agent_id", "task" (when known),
  "summary" (the first 200 characters of the agent's final message)}.
A stop without an agent type is a helper of Claude Code itself, not an agent, and is not logged.
Every line also has "ts" and "session_id". Nothing is read from transcripts and nothing
leaves the machine. Never blocks: any error is swallowed so a logging fault can't
stop an agent. Add result, tokens or a note with `python3 scripts/team_log.py run ...`.
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hooklib import project_dir, read_payload  # noqa: E402

LOG_REL = Path("private") / "team" / "runs.jsonl"


def start_entry(payload: dict) -> dict:
    tin = payload.get("tool_input") or {}
    return {
        "ts": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "event": "agent_start",
        "agent_type": tin.get("subagent_type") or "general-purpose",
        "task": tin.get("description"),
        "session_id": payload.get("session_id"),
    }


def entry(payload: dict) -> dict:
    if payload.get("hook_event_name") == "PreToolUse":
        return start_entry(payload)
    aid = payload.get("agent_id")
    task = next((t.get("description") for t in payload.get("background_tasks") or []
                 if isinstance(t, dict) and t.get("id") == aid), None)
    return {
        "ts": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "event": "subagent_stop",
        "agent_type": (payload.get("agent_type") or "unknown"),
        "agent_id": aid,
        "task": task,
        "summary": " ".join(str(payload.get("last_assistant_message") or "").split())[:200] or None,
        "session_id": payload.get("session_id"),
    }


def write(payload: dict, log: Path | None = None) -> Path:
    path = log or project_dir(payload) / LOG_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry(payload), ensure_ascii=False) + "\n")
    return path


def main() -> int:
    try:
        payload = read_payload()
        event = (payload or {}).get("hook_event_name", "SubagentStop")
        if payload and ((event == "SubagentStop" and payload.get("agent_type")) or (event == "PreToolUse" and payload.get("tool_name") == "Agent")):
            write(payload)
    except Exception:  # noqa: BLE001 - logging must never stop an agent
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
