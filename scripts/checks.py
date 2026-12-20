#!/usr/bin/env python3
"""Code checks run before the Reviewer sees a piece.

    python3 scripts/checks.py limits blog-data/draft.md video-data/shorts/12-x/script.md
    cat reply.txt | python3 scripts/checks.py limits -

`limits` (G25): the content-limit scan. Every line of every file is matched against the
private terms list (private/public-denylist.txt, the list pre-commit uses: employer,
client and other names that never appear in public text). Matching ignores case and,
for terms that start or end with a letter or digit, respects word edges, so a short term
doesn't fire inside a longer word. Exit 1 with one line per hit; exit 0 when clean.
The scan backs up the content-limit rules; it does not replace reading them.

Identity values from config.json are not scanned here: a post may name the newsletter or
link the blog. pre-commit still keeps those out of public repo files.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DENYLIST = REPO / "private" / "public-denylist.txt"


def load_terms(path: Path) -> list[str]:
    if not path.is_file():
        return []
    return [l.strip() for l in path.read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.lstrip().startswith("#")]


def pattern(term: str) -> re.Pattern:
    left = r"(?<![A-Za-z0-9])" if term[:1].isalnum() else ""
    right = r"(?![A-Za-z0-9])" if term[-1:].isalnum() else ""
    return re.compile(left + re.escape(term) + right, re.IGNORECASE)


def scan(text: str, terms: list[str]) -> list[tuple[int, str]]:
    pats = [(t, pattern(t)) for t in dict.fromkeys(terms)]
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        for term, pat in pats:
            if pat.search(line):
                hits.append((n, term))
    return hits


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    lim = sub.add_parser("limits", help="scan files against the private terms list (G25)")
    lim.add_argument("files", nargs="+", help="files to scan; - reads stdin")
    lim.add_argument("--terms", type=Path, default=DENYLIST, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)

    terms = load_terms(a.terms)
    if not terms:
        print(f"warning: no terms list at {a.terms}; nothing to scan against", file=sys.stderr)
        return 0
    found = 0
    for f in a.files:
        text = sys.stdin.read() if f == "-" else Path(f).read_text(encoding="utf-8", errors="ignore")
        for n, term in scan(text, terms):
            shown = term if len(term) <= 40 else term[:37] + "..."
            print(f"{f}:{n}: contains a private term ('{shown}'); content limits (G25)")
            found += 1
    if found:
        print(f"{found} hit(s): remove them before review; do not reword around a limit.", file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
