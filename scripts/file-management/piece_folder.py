"""Finds the files of one piece. Shared by the scripts, so only this file knows the layout.

A piece in work keeps its files in subfolders: artifacts/ (what goes out), drafts/, research/, tasks/ and
working-files/ (what only the making needs). Pieces published before 24 Dec 2026 have most files at the top.
Every function here works for both. Standard library only.
"""
from __future__ import annotations

from pathlib import Path

SUBS = ("artifacts", "drafts", "research", "tasks", "working-files")


def home(path: Path) -> Path:
    """The piece's folder, from a file or subfolder of it."""
    p = path if path.is_dir() else path.parent
    return p.parent if p.name in SUBS else p


def match(folder: Path, pattern: str) -> list[Path]:
    """Every file with that name or pattern, at the top or in one of the subfolders."""
    return [f for d in (folder, *(folder / s for s in SUBS)) for f in sorted(d.glob(pattern)) if f.is_file()]


def find(folder: Path, name: str) -> Path:
    """The file with that name; if there is none, the path it would have at the top."""
    return next(iter(match(folder, name)), folder / name)


def place(source: Path, sub: str, name: str) -> Path:
    """Where a result made from `source` belongs: in the piece's `sub` folder, or next to a source that lies flat."""
    out = source.parent.parent / sub / name if source.parent.name in SUBS else source.with_name(name)
    out.parent.mkdir(parents=True, exist_ok=True)
    return out
