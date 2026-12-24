"""Shared helpers for the team guard hooks (owner_map, git_safety, no_delete, log_run).

Hook contract used throughout: read the payload as JSON on stdin; to refuse a tool call,
print a PreToolUse "deny" decision on stdout; print nothing for "no opinion". Exit 0.
Standard library only.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path


def read_payload() -> dict | None:
    raw = sys.stdin.read()
    try:
        return json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        return None


def deny(reason: str) -> None:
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


def project_dir(payload: dict) -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or ".").resolve()


def agent_type(payload: dict) -> str | None:
    """The agent's type without any plugin prefix ("content-pipeline:operator" -> "operator").
    None in the owner's own session, whose payload carries neither field. An agent started by a
    chat has agent_id and agent_type; one started by itself (`claude -p --agent`) has only
    agent_type, so either field marks an agent."""
    if not (payload.get("agent_id") or payload.get("agent_type")):
        return None
    return (payload.get("agent_type") or "unknown").split(":")[-1]


def rel_path(path: str, base: Path) -> str | None:
    """Path relative to the project, with / separators; None if it lies outside."""
    if not path:
        return None
    p = Path(os.path.expanduser(path))
    if not p.is_absolute():
        p = base / p
    try:
        return Path(os.path.normpath(p)).relative_to(base).as_posix()
    except ValueError:
        return None


# Shell parsing: split on newlines, ;, &&, ||, | so each simple command is judged alone.
SEGMENTS = re.compile(r"\n|;|&&|\|\||\|")


def segments(cmd: str) -> list[str]:
    return [s.strip() for s in SEGMENTS.split(cmd) if s.strip()]


def strip_prefix(seg: str) -> str:
    """Drop leading `sudo`, `env`, VAR=value assignments and `cd x &&`-style noise."""
    seg = re.sub(r"^(sudo\s+|env\s+)+", "", seg)
    seg = re.sub(r"^(\w+=\S*\s+)+", "", seg)
    return seg


def words(seg: str) -> list[str]:
    try:
        import shlex
        return shlex.split(seg, comments=False, posix=True)
    except ValueError:
        return seg.split()
