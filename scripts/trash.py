#!/usr/bin/env python3
"""Move files or folders to private/trash/<YYYY-MM-DD>/ instead of deleting them (G27).

    python3 scripts/trash.py content/active/article-x/old-draft.md content/active/short-x/take2.mp3

A path inside the repo keeps its relative path under the day's folder; a path outside goes
under _outside/<absolute path>. A name already in today's trash gets a numbered suffix, so
nothing is overwritten. Only the owner empties the trash. Standard library only.
"""
from __future__ import annotations

import datetime as dt
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def destination(src: Path, day: Path) -> Path:
    try:
        rel = src.relative_to(REPO)
    except ValueError:
        rel = Path("_outside") / src.relative_to(src.anchor)
    dest = day / rel
    n = 1
    while dest.exists():
        dest = dest.with_name(f"{rel.stem}.{n}{rel.suffix}")
        n += 1
    return dest


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__.strip().splitlines()[0])
        return 2
    day = REPO / "private" / "trash" / dt.date.today().isoformat()
    bad = 0
    for arg in argv:
        src = Path(arg).expanduser()
        src = (src if src.is_absolute() else Path.cwd() / src).resolve()
        if not src.exists() and not src.is_symlink():
            print(f"not found: {arg}", file=sys.stderr)
            bad += 1
            continue
        trash = REPO / "private" / "trash"
        if src == REPO or src == trash or trash in src.parents:
            print(f"refused: {arg} is the repo, the trash, or already in it", file=sys.stderr)
            bad += 1
            continue
        dest = destination(src, day)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dest))
        print(f"trashed: {arg} -> {dest.relative_to(REPO)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
