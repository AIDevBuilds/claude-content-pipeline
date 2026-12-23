#!/usr/bin/env python3
"""
PostToolUse note: after a file moves, name the untracked files that still use its old path.

Searches that respect .gitignore (`git grep`, the Grep tool) never see private/, blog-data/,
video-data/ or the memory notes, so a rename there leaves old paths behind without anyone
noticing. After a Bash `mv`, `git mv` or `scripts/trash.py`, this hook looks for the old path
in files git does not track and in this project's memory folder, and tells Claude which lines
to look at. Tracked files are left out: a normal search already finds those.

It only adds a note. It never blocks, never edits, and prints paths and line numbers, not text.
Wired to PostToolUse and PostToolUseFailure (a move can succeed in a command that fails later).

Not covered: moves made inside a script or a heredoc, paths built from shell variables, and text that names
only the bare file name. Any error means no note.
"""

from __future__ import annotations

import fnmatch
import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hooklib import project_dir, read_payload, rel_path, segments, strip_prefix, words  # noqa: E402

SKIP_DIRS = {"node_modules", "__pycache__", "trash", "archive", "reports", "results", "secrets", "temp-code"}
SUFFIXES = {".md", ".txt", ".json", ".html", ".js", ".ts", ".tsx", ".py", ".sh", ".yml", ".yaml", ".toml"}
SENSITIVE = re.compile(r"credential|client_secret|service-account|token", re.I)
HEREDOC = re.compile(r"(<<-?\s*(['\"]?)(\w+)\2[^\n]*\n).*?^\s*\3[ \t]*$", re.S | re.M)
REDIRECT = re.compile(r"(\d*|&)(>>?|>\||<)(&?.*)")
MAX_BYTES, MAX_LINES, MAX_MOVED = 3_000_000, 15, 50


def without_redirects(args: list[str]) -> list[str]:
    """Drop `2>&1`, `>file` and `2> file`: they are not files the command moves."""
    out, skip = [], False
    for a in args:
        m = None if skip else REDIRECT.fullmatch(a)
        if not skip and not m:
            out.append(a)
        skip = bool(m and not m[3])  # a bare `>` takes the next word as its file
    return out


def moves(cmd: str, cwd: Path) -> list[tuple[Path, Path | None]]:
    """(old path, destination) for every move in the command; destination None for trash.py."""
    out: list[tuple[Path, Path | None]] = []
    here = cwd
    for seg in segments(HEREDOC.sub(r"\1", cmd)):  # a heredoc is text, not commands
        w = without_redirects(words(strip_prefix(seg.lstrip("({ "))))
        if not w:
            continue
        if w[0] == "cd" and len(w) == 2 and "$" not in w[1]:
            here = here / os.path.expanduser(w[1])
            continue
        base, args, trash = here, [], False
        if w[0] == "mv":
            args = w[1:]
        elif w[0] == "git" and w[1:2] == ["mv"]:
            args = w[2:]
        elif w[0] == "git" and w[1:2] == ["-C"] and w[3:4] == ["mv"]:
            base, args = here / os.path.expanduser(w[2]), w[4:]
        else:
            at = next((i for i, a in enumerate(w[:3]) if Path(a).name == "trash.py"), None)
            if at is None:
                continue
            args, trash = w[at + 1:], True
        paths = [a for a in args if not a.startswith("-")]
        if any("$" in p or "`" in p for p in paths) or len(paths) < (1 if trash else 2):
            continue
        dest = None if trash else base / os.path.expanduser(paths.pop())
        for p in paths:
            src = base / os.path.expanduser(p)
            if any(c in src.name for c in "*?["):
                if dest and dest.is_dir():
                    out += [(src.parent / n, dest) for n in sorted(os.listdir(dest)) if fnmatch.fnmatch(n, src.name)]
            else:
                out.append((src, dest))
    return out


def moved_paths(cmd: str, cwd: Path, base: Path) -> list[str]:
    """Project-relative old paths that are really gone and whose destination exists."""
    found: list[str] = []
    # The shell may report the folder a `cd` in this command ended in, so also try the project root.
    for src, dest in moves(cmd, cwd) + (moves(cmd, base) if cwd != base else []):
        rel = rel_path(str(src), base)
        if not rel or rel == "." or os.path.lexists(src) or rel in found:
            continue
        if dest is not None and not dest.exists():
            continue
        if dest is None and not any((base / "private/trash").glob(f"*/{glob.escape(rel)}")):
            continue  # trash.py did not take it: a typo, or words that only follow its name
        found.append(rel)
    return found[:MAX_MOVED]


def tracked(base: Path) -> set[str]:
    run = subprocess.run(["git", "ls-files", "-z"], capture_output=True, text=True, cwd=base, timeout=5)
    return set(run.stdout.split("\0")) if run.returncode == 0 else set()


def memory_dir(base: Path, home: Path | None = None) -> Path:
    return (home or Path.home()) / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(base)) / "memory"


def candidates(root: Path, skip: set[str]):
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for name in sorted(files):
            p = Path(folder) / name
            if name.startswith(".") or p.suffix.lower() not in SUFFIXES or SENSITIVE.search(name):
                continue
            if p.is_file() and p.relative_to(root).as_posix() not in skip and p.stat().st_size <= MAX_BYTES:
                yield p


def pointers(old: list[str], base: Path, memory: Path) -> list[str]:
    alts = "|".join(re.escape(o) for o in sorted(old, key=len, reverse=True))
    pat = re.compile(rf"(?:(?<![\w/.-])|(?<=\./)|(?<={re.escape(str(base))}/))(?:{alts})(?![\w-]|\.\w)")
    hits: list[str] = []
    for root, skip, label in ((base, tracked(base), ""), (memory, set(), "memory/")):
        for p in candidates(root, skip) if root.is_dir() else ():
            text = p.read_text(encoding="utf-8", errors="ignore")
            if not any(o in text for o in old):
                continue
            where = label + p.relative_to(root).as_posix()
            hits += [f"{where}:{n}" for n, line in enumerate(text.splitlines(), 1) if pat.search(line)]
    return hits


def note(payload: dict, memory: Path | None = None) -> str | None:
    if payload.get("tool_name") != "Bash":
        return None
    cmd = (payload.get("tool_input") or {}).get("command", "")
    if "mv" not in cmd and "trash.py" not in cmd:
        return None
    base = project_dir(payload)
    old = moved_paths(cmd, Path(payload.get("cwd") or base), base)
    hits = pointers(old, base, memory or memory_dir(base)) if old else []
    if not hits:
        return None
    more = f"\n- and {len(hits) - MAX_LINES} more" if len(hits) > MAX_LINES else ""
    names = ", ".join(old[:3]) + (f" and {len(old) - 3} more" if len(old) > 3 else "")
    return (f"Moved: {names}. Files git does not track still use the old path, and git grep does not "
            "search them:\n- " + "\n- ".join(hits[:MAX_LINES]) + more
            + "\nUpdate the lines that are still live and leave records of the past as they are. "
              "If you don't update one, tell the user.")


def main() -> int:
    try:
        payload = read_payload()
        text = note(payload) if payload else None
    except Exception:  # a note is never worth breaking a command for
        return 0
    if text:
        json.dump({"hookSpecificOutput": {"hookEventName": payload.get("hook_event_name") or "PostToolUse",
                                          "additionalContext": text}}, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
