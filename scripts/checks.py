#!/usr/bin/env python3
"""Code checks run before the Reviewer sees a piece.

    python3 scripts/checks.py all blog-data/draft.md          # both checks; what the review loops run
    python3 scripts/checks.py limits blog-data/draft.md video-data/shorts/12-x/script.md
    cat reply.txt | python3 scripts/checks.py voice -

`limits` (G25): the content-limit scan. Every line of every file is matched against the
private terms list (private/public-denylist.txt, the list pre-commit uses: employer,
client and other names that never appear in public text). Matching ignores case and,
for terms that start or end with a letter or digit, respects word edges, so a short term
doesn't fire inside a longer word. Exit 1 with one line per hit; exit 0 when clean.
The scan backs up the content-limit rules; it does not replace reading them.

Identity values from config.json are not scanned here: a post may name the newsletter or
link the blog. pre-commit still keeps those out of public repo files.

`voice`: words, phrases and dashes that read as generated, from scripts/voice_rules.json (the
copy-reviewer agent reads the same file). A BLOCK exits 1. A note never fails: the word may be right
where it stands, and the Reviewer decides. Links, inline code, HTML comments, front matter and code
blocks with a programming language are skipped; plain blocks are read, because post text is kept in them.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DENYLIST = REPO / "private" / "public-denylist.txt"
VOICE_RULES = REPO / "scripts" / "voice_rules.json"
PROSE_FENCES = {"", "text", "txt", "md", "markdown", "plain", "plaintext"}
GAP = r"(?:[^\S\n]+|[^\S\n]*\n[^\S\n]*)"  # a space, or one line break, never a new paragraph
SKIPPED = re.compile(r"(?s)\A---\n.*?\n---(?=\n)|<!--.*?-->|(?<=\])\([^()\n]*(?:\([^()\n]*\)[^()\n]*)*\)|<?\bhttps?://[^\s)>\]]+|"
                     r"(`+)(?!`)[^\n]*?(?<!`)\1(?!`)|</?[a-zA-Z][^<>\n]*>|(?<![\w/])[\w./-]*/[\w.-]+\.\w{2,4}\b")
DASH = re.compile(r"\u2014|(?<!\d)\u2013|\u2013(?!\d)|(?<=\w)--(?=\w)|(?<=\S) --(?=\s)")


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


def prose(text: str) -> str:
    """The text with everything that is not copy blanked out. Same length, same lines."""
    def blank(s: str) -> str:
        return re.sub(r"[^\n]", "\0", s)
    out, fence, keep = [], None, True
    for line in text.replace("\u2019", "'").splitlines(keepends=True):
        m = re.match(r"\s*(`{3,}|~{3,})\s*([\w+-]*)", line)
        if fence is None and m:
            fence, keep = m[1], m[2].lower() in PROSE_FENCES
            out.append(blank(line))
        elif fence and re.match(rf"\s*{re.escape(fence[0])}{{{len(fence)},}}\s*$", line):
            fence, keep = None, True
            out.append(blank(line))
        else:
            out.append(line if keep else blank(line))
    return SKIPPED.sub(lambda m: blank(m[0]), "".join(out))


def voice(text: str, rules: list[dict]) -> list[dict]:
    """Every match: {line, id, name, level, found, why}, in reading order."""
    body, hits = prose(text), []
    starts = [0] + [m.end() for m in re.finditer(r"\n[^\S\n]*\n", body)]
    for r in rules:
        if r.get("builtin") == "dash":
            pat = DASH
        else:
            pat = re.compile(r"(?<![\w-])(?:" + "|".join(r["terms"]).replace(" ", GAP) + r")(?!\w)", re.IGNORECASE)
        found = list(pat.finditer(body))
        if r.get("min", 1) > 1:
            def group(m, whole=r.get("scope") == "piece"):
                return 0 if whole else sum(s <= m.start() for s in starts)
            count: dict = {}
            for m in found:
                count[group(m)] = count.get(group(m), 0) + 1
            found = [m for m in found if count[group(m)] >= r["min"]]
        for m in found:
            near = body[max(0, m.start() - 25):m.end() + 25].replace("\0", "")
            hits.append({"line": body.count("\n", 0, m.start()) + 1, "at": m.start(), "id": r["id"], "name": r["name"], "level": r["level"],
                         "found": " ".join(m[0].split()), "near": " ".join(near.split()), "why": r["why"]})
    return sorted(hits, key=lambda h: h["at"])


def run_voice(name: str, text: str, rules: list[dict]) -> int:
    """Prints the matches of one file; returns how many block."""
    hits, told = voice(text, rules), set()
    for h in hits:
        why = "" if h["id"] in told else f"  ({h['why']})"
        told.add(h["id"])
        label = "BLOCK" if h["level"] == "block" else "note "
        print(f"{name}:{h['line']}: {label} {h['id']} {h['name']} '{h['found']}' in \"{h['near']}\"{why}")
    return sum(h["level"] == "block" for h in hits)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    lim = sub.add_parser("limits", help="scan files against the private terms list (G25)")
    lim.add_argument("files", nargs="+", help="files to scan; - reads stdin")
    lim.add_argument("--terms", type=Path, default=DENYLIST, help=argparse.SUPPRESS)
    voi = sub.add_parser("voice", help="find words, phrases and dashes that read as generated")
    voi.add_argument("files", nargs="+", help="files to check; - reads stdin")
    both = sub.add_parser("all", help="limits and voice; run this before the Reviewer")
    both.add_argument("files", nargs="+", help="files to check; - reads stdin")
    both.add_argument("--terms", type=Path, default=DENYLIST, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)

    texts = [(f, sys.stdin.read() if f == "-" else Path(f).read_text(encoding="utf-8", errors="ignore")) for f in a.files]
    failed = run_limits(texts, a.terms) if a.cmd in ("limits", "all") else 0
    if a.cmd in ("voice", "all"):
        rules = json.loads(VOICE_RULES.read_text(encoding="utf-8"))["rules"]
        blocked = sum(run_voice(f, text, rules) for f, text in texts)
        if blocked:
            print(f"{blocked} voice hit(s) to fix before review. A dash or word inside an exact quote or a title stays; say so.",
                  file=sys.stderr)
            failed = 1
    return failed


def run_limits(texts: list[tuple[str, str]], path: Path) -> int:
    terms = load_terms(path)
    if not terms:
        print(f"warning: no terms list at {path}; nothing to scan against", file=sys.stderr)
        return 0
    found = 0
    for f, text in texts:
        for n, term in scan(text, terms):
            shown = term if len(term) <= 40 else term[:37] + "..."
            print(f"{f}:{n}: contains a private term ('{shown}'); content limits (G25)")
            found += 1
    if found:
        print(f"{found} hit(s): remove them before review; do not reword around a limit.", file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
