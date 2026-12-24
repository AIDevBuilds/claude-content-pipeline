#!/usr/bin/env python3
"""Writes <contentDir>/index.md: one list of every piece, made from the manifest.json in each folder. Never edit the list by hand.

    python3 scripts/file-management/content_index.py           write the list
    python3 scripts/file-management/content_index.py --check   exit 1 if a folder has no correct record, or the list is out of date

The fields of manifest.json and what they may hold: scripts/validation/schemas/manifest.schema.json.
What nobody knows is null, and the list shows it as "missing", never as a guess. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "validation"))
from schema_check import problems  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((REPO / "scripts/validation/schemas/manifest.schema.json").read_text(encoding="utf-8"))
KINDS = ("article", "newsletter", "short", "video", "x", "linkedin")
PLACES = {"articles": "article", "newsletters": "newsletter", "shorts": "short", "videos": "video", "x": "x", "linkedin": "linkedin"}


def pieces(content: Path) -> tuple[list[dict], list[str]]:
    rows, wrong = [], []
    folders = [(d, place, None) for place in ("active", "parked") for d in sorted((content / place).glob("*"))]
    folders += [(d, "published", kind) for name, kind in PLACES.items() for d in sorted((content / "published" / name).glob("*"))]
    for d, status, kind in folders:
        if not d.is_dir(): continue
        where = d.relative_to(content).as_posix()
        try:
            r = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
            if not isinstance(r, dict): raise ValueError("not a record")
        except (OSError, ValueError):
            wrong.append(f"{where}: no readable manifest.json"); r = {}
        if r: wrong += [f"{where}/manifest.json: {p}" for p in problems(r, SCHEMA)]
        kind = kind or (d.name.split("-")[0] if d.name.split("-")[0] in KINDS else None)
        if r and r.get("type") != kind: wrong.append(f"{where}: manifest.json says type {r.get('type')}, the folder says {kind}")
        if r and r.get("status") != status: wrong.append(f"{where}: manifest.json says {r.get('status')}, the folder says {status}")
        if r and status == "published" and r.get("date") != d.name[:10]: wrong.append(f"{where}: manifest.json says {r.get('date')}, the folder says {d.name[:10]}")
        rows.append({**r, "type": kind, "status": status, "where": where})
    return rows, wrong


def page(rows: list[dict]) -> str:
    cell = lambda v: " ".join(str(v).split()).replace("|", "\\|") if v not in (None, "") else "missing"
    out = ["# Every piece", "", "Written by `scripts/file-management/content_index.py`. Don't edit it by hand."]
    for title, status in (("In work", "active"), ("Parked", "parked"), ("Published", "published")):
        mine = [r for r in rows if r["status"] == status]
        out += ["", f"## {title} ({len(mine)})"]
        for kind in KINDS:
            some = sorted((r for r in mine if r["type"] == kind), key=lambda r: (r.get("date") or "", r.get("number") or 0), reverse=True)
            if not some: continue
            numbered = kind in ("short", "newsletter")
            out += ["", f"### {kind}", "", f"| Date | {'No. | ' if numbered else ''}Title | Link | Folder |", f"|---|{'---|' if numbered else ''}---|---|---|"]
            out += [f"| {cell(r.get('date')) if status == 'published' else r.get('date') or ''} | {cell(r.get('number')) + ' | ' if numbered else ''}{cell(r.get('title'))} | "
                    f"{cell(r.get('link')) if status == 'published' else r.get('link') or ''} | [{r['where'].split('/')[-1]}]({r['where']}/) |" for r in some]
        if not mine: out += ["", "Nothing."]
        odd = [r["where"] for r in mine if r["type"] not in KINDS]
        if odd: out += ["", "Unknown type: " + ", ".join(odd)]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None, root: Path = REPO) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    try: name = json.loads((root / "config.json").read_text(encoding="utf-8")).get("output", {}).get("contentDir", "workspace")
    except (OSError, ValueError): name = "workspace"
    content = root / name
    if not content.is_dir(): print(f"no folder {name}/"); return 2
    rows, wrong = pieces(content); text, f = page(rows), content / "index.md"
    old = f.read_text(encoding="utf-8") if f.is_file() else ""
    if a.check and old != text: wrong.append(f"{name}/index.md is out of date: run python3 scripts/file-management/content_index.py")
    if not a.check: f.write_text(text, encoding="utf-8")
    for w in wrong: print("LOOK " + w)
    print(f"{len(rows)} pieces, {len(wrong)} to look at")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
