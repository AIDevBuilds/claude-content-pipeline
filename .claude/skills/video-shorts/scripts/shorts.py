"""Finds a Short's name, its number and the Shorts before it. Shared by the scripts in this folder.

A Short in work is <content>/active/short-<slug>/, a published one <content>/published/shorts/<YYYY-MM-DD>-<slug>/.
Its number is in manifest.json ("number"), not in the folder name. Where the files lie inside it: piece_folder.py."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts/file-management"))
from piece_folder import find, home, match, place  # noqa: E402,F401  (used by the scripts next to this one)


def slug(folder: Path) -> str: return re.sub(r"^(?:\d{4}-\d\d-\d\d|short)-", "", folder.name)


def number(folder: Path) -> int | None:
    try: n = json.loads((folder / "manifest.json").read_text(encoding="utf-8")).get("number")
    except (OSError, ValueError, AttributeError): return None
    return n if isinstance(n, int) else None


def earlier(folder: Path, last: int) -> list[Path]:
    """The folders of the Shorts before this one, the newest first. Others still in work count as the newest."""
    me = home(folder.resolve())
    key = lambda d: (d.name[:10], number(d) or 0, d.name)
    work = me.parent.name == "active"
    shelf = me.parent.parent / "published" / "shorts" if work else me.parent
    out = sorted((d for d in shelf.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]-*") if d.is_dir() and d != me), key=key, reverse=True)
    others = sorted(d for d in me.parent.glob("short-*") if d.is_dir() and d != me) if work else []
    return (others + [d for d in out if work or key(d) < key(me)])[:last]
