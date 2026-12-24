#!/usr/bin/env python3
"""
PreToolUse guard (G10): one writer per file.

Every record file (logs, targets, lessons, the planner, the decision queue) has one owner
agent. This hook refuses a subagent's write to a file it does not own. The map lives in
private/team/owners.json (shape: .claude/hooks/owners.example.json):

    {"owners": {"content/tracking/lessons.md": "memory-manager",
                "private/planning/plan/*": "operator",
                "private/planning/pending.md": "main",
                ".claude/*": "owner-only"}}

Patterns are project-relative fnmatch globs (`*` also crosses folders). The value is an
agent type, a list of agent types, "main" (only the main session writes it) or
"owner-only" (no agent writes it; the owner does, in the main session).

Scope: subagents only. The main session is the owner's own session and is not limited
here. With no map file, the hook has no opinion.

Checked tools: Edit, Write, MultiEdit, NotebookEdit, and Bash segments that write a path
(redirects, tee, cp, mv, sed -i, touch, truncate).
"""

from __future__ import annotations

import fnmatch
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hooklib import agent_type, deny, project_dir, read_payload, rel_path, segments, strip_prefix, words  # noqa: E402

MAP_REL = Path("private") / "team" / "owners.json"
FILE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
REDIRECT = re.compile(r">>?\s*(['\"]?)([^\s'\"]+)\1")


def load_map(base: Path, map_path: Path | None = None) -> dict[str, list[str]]:
    f = map_path or base / MAP_REL
    if not f.is_file():
        return {}
    raw = json.loads(f.read_text(encoding="utf-8")).get("owners", {})
    return {pat: ([v] if isinstance(v, str) else list(v)) for pat, v in raw.items()}


def owners_of(rel: str, owners: dict[str, list[str]]) -> list[str] | None:
    for pat, who in owners.items():
        if fnmatch.fnmatch(rel, pat):
            return who
    return None


def written_paths(tool: str, tin: dict) -> list[str]:
    if tool in FILE_TOOLS:
        return [tin.get("file_path") or tin.get("notebook_path") or ""]
    if tool != "Bash":
        return []
    out: list[str] = []
    for seg in segments(tin.get("command", "")):
        out += [m.group(2) for m in REDIRECT.finditer(seg) if m.group(2) not in ("/dev/null", "&1", "&2")]
        w = words(strip_prefix(seg))
        if not w:
            continue
        if w[0] in ("tee", "touch", "truncate"):
            out += [a for a in w[1:] if not a.startswith("-")]
        elif w[0] in ("cp", "mv", "install", "rsync") and len(w) >= 3:
            out.append(w[-1])
        elif w[0] == "sed" and any(a == "-i" or a.startswith("-i") or a == "--in-place" for a in w[1:]):
            out.append(w[-1])
    return out


def decide(payload: dict, map_path: Path | None = None) -> str | None:
    who = agent_type(payload)
    if who is None:
        return None
    base = project_dir(payload)
    owners = load_map(base, map_path)
    if not owners:
        return None
    for path in written_paths(payload.get("tool_name", ""), payload.get("tool_input") or {}):
        rel = rel_path(path, base)
        if rel is None:
            continue
        allowed = owners_of(rel, owners)
        if allowed is None or who in allowed:
            continue
        owner = "the owner only" if allowed == ["owner-only"] else (
            "the main session" if allowed == ["main"] else ", ".join(allowed))
        return (f"{rel} is written only by {owner} (one writer per file, G10); you are '{who}'. "
                "Put the change in your hand-over for the owner of that file instead.")
    return None


def main() -> int:
    payload = read_payload()
    if payload is None:
        return 0
    why = decide(payload)
    if why:
        deny(why)
    return 0


if __name__ == "__main__":
    sys.exit(main())
