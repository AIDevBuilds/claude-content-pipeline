#!/usr/bin/env python3
"""
PreToolUse guard (G27): no hard deletes.

Refuses shell commands that delete files (rm, rmdir, unlink, shred, `find ... -delete`,
`find ... -exec rm`, Python os.remove / os.unlink / shutil.rmtree / Path.unlink) unless
every target is scratch:
  - the session scratchpad (the payload's scratchpad_dir) or a claude-* folder under /tmp
    or /private/tmp;
  - workspace/.cache/ (render scratch, safe to delete);
  - __pycache__ folders, .pyc files and .DS_Store files;
  - config/STOP (the /go command).
Anything else goes to trash/<date>/ with scripts/file-management/trash.py; only the owner empties it.

Applies to the main session and to subagents. Variables assigned earlier in the same
command (T=/path; rm -rf $T) and the environment are expanded; a target that still holds
a variable, a glob into the project, or command substitution is refused.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hooklib import deny, project_dir, read_payload, segments, strip_prefix, words  # noqa: E402

DELETERS = {"rm", "rmdir", "unlink", "shred", "srm"}
PY_DELETE = re.compile(r"\b(os\.remove|os\.unlink|os\.rmdir|shutil\.rmtree|\.unlink\(|\.rmdir\()")
ASSIGN = re.compile(r"^(?:export\s+)?([A-Za-z_]\w*)=(.*)$")
VAR = re.compile(r"\$\{?([A-Za-z_]\w*)\}?")
SCRATCH_REL = ("workspace/.cache/", "config/STOP")
TMP_ROOTS = ("/tmp/claude-", "/private/tmp/claude-")


def expand(arg: str, env: dict[str, str]) -> str:
    return VAR.sub(lambda m: env.get(m.group(1), m.group(0)), os.path.expanduser(arg))


def is_scratch(target: str, base: Path, scratch: str | None) -> bool:
    if "$" in target or "`" in target or "$(" in target:
        return False
    p = Path(target)
    full = os.path.normpath(str(p if p.is_absolute() else base / p))
    if scratch and (full == os.path.normpath(scratch) or full.startswith(os.path.normpath(scratch) + os.sep)):
        return True
    if any(full.startswith(r) for r in TMP_ROOTS):
        return True
    name = os.path.basename(full)
    if name in ("__pycache__", ".DS_Store") or name.endswith(".pyc") or "/__pycache__/" in full + "/":
        return True
    try:
        rel = Path(full).relative_to(base).as_posix()
    except ValueError:
        return False
    if any(c in rel for c in "*?[") and not rel.startswith("workspace/.cache/"):
        return False
    return rel == "config/STOP" or rel.startswith("workspace/.cache/") or rel == "workspace/.cache"


def targets(w: list[str]) -> list[str] | None:
    """Paths a deleting command removes; None if it is not a deleting command."""
    if w[0] in DELETERS:
        return [a for a in w[1:] if not a.startswith("-")] or ["(no path)"]
    if w[0] == "find" and ("-delete" in w or any(a == "-exec" and i + 1 < len(w) and w[i + 1] in DELETERS
                                                   for i, a in enumerate(w))):
        roots = []
        for a in w[1:]:
            if a.startswith("-") or a in ("(", ")", "!"):
                break
            roots.append(a)
        return roots or ["."]
    return None


def decide(payload: dict) -> str | None:
    if payload.get("tool_name") != "Bash":
        return None
    cmd = (payload.get("tool_input") or {}).get("command", "")
    base = project_dir(payload)
    scratch = payload.get("scratchpad_dir")
    env = dict(os.environ)
    if re.search(r"\bpython3?\b[^\n]*\s-c\b", cmd) and PY_DELETE.search(cmd):
        return ("Refused: this Python one-liner deletes files. No hard deletes (G27): move them with "
                "`python3 scripts/file-management/trash.py <path>...` instead.")
    for seg in segments(cmd):
        m = ASSIGN.match(seg)
        if m and " " not in m.group(2).strip().strip("'\""):
            env[m.group(1)] = expand(m.group(2).strip().strip("'\""), env)
            continue
        w = words(strip_prefix(seg))
        if not w:
            continue
        found = targets(w)
        if found is None:
            continue
        bad = [t for t in found if not is_scratch(expand(t, env), base, scratch)]
        if bad:
            shown = ", ".join(bad[:3]) + (" ..." if len(bad) > 3 else "")
            return (f"Refused: '{w[0]}' would hard-delete {shown}. No hard deletes (G27): run "
                    f"`python3 scripts/file-management/trash.py {' '.join(bad[:3])}` to move it to trash/<date>/, "
                    "which only the owner empties. Scratch (the session scratchpad, workspace/.cache/) "
                    "may be deleted.")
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
