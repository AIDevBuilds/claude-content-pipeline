#!/usr/bin/env python3
"""Tests for scripts/validation/checks.py: limits (G25) and voice. Run with:  python3 tests/scripts/test_checks.py

Uses its own planted terms; the real private list is never read here."""

import io
import json
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/validation"))
from checks import VOICE_RULES, main as checks_main, scan, voice  # noqa: E402

RULES = json.loads(VOICE_RULES.read_text(encoding="utf-8"))["rules"]

# text -> the rule ids found, in order; a "!" marks one that blocks
VOICE = {
    "a failing service \u2014 three layers": "P1!",
    "a failing service \u2013 three layers": "P1!",
    "a failing service -- three layers": "P1!",
    "a failing service--three layers": "P1!",
    "between 10\u201320 retries, or run `npm test -- --watch`": "",
    "pass --force to it, or --base main": "",
    "| a | b |\n|---|---|\n\n---\n": "",
    "We delve into a pivotal, seamless game-changer.": "V1! V1! V1! V1!",
    "Crucially, it's worth\nnoting this.": "V1! V1!",
    "It\u2019s worth noting this.": "V1!",
    "unlock the row, then use a robust estimator": "V2 V2",
    "Additionally, we enhance it.": "V3 V3",
    "Additionally, it runs.\n\nWe enhance it.": "",
    "The underscore in the name matters. Additionally, it runs.": "",
    "It quietly fails.": "",
    "It quietly fails.\n\nThen it quietly retries.": "V4 V4",
    "Great question! I hope this helps, let me know if it works.": "R1! R1! R1!",
    "The alert let me know the queue was full.": "",
    "In this post, we will explore retries. Let's dive in.": "R2! R2!",
    "In this post I use Postgres 18.": "",
    "At its core, a queue is a buffer. Honestly?": "F1 F1",
    "In order to utilize the cache": "C1 C1",
    "CPU utilization rose to 90%": "",
    "![The four points](images/judge-landscape\u2014v2.png) and https://x.example/enhancing-robust-delve": "",
    "[a robust pattern](https://x.example/a_(b)_delve)": "V2",
    "saved as images/specs/judge-landscape.json": "",
    "`delve` and <!-- a pivotal \u2014 note --> plain": "",
    "```python\nlock.unlock()  # delve\n```\nafter": "",
    "```\nWe delve into it.\n```": "V1!",
    "```text\nWe delve into it.\n```\n~~~js\n// crucial\n~~~\npivotal": "V1! V1!",
    "---\ntitle: a \u2014 b\n---\nplain text": "",
    "Retry budgets cap load during outages.": "",
}

TERMS = ["Acme Widgets", "Zorbcorp", "ACM", "#ops-room"]


def run(args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = checks_main(args)
    return rc, out.getvalue()


def main() -> int:
    results = []
    results.append(("planted term found with its line", scan("intro\nWe used acme widgets here.\n", TERMS) == [(2, "Acme Widgets")]))
    results.append(("case ignored", scan("ZORBCORP", TERMS) == [(1, "Zorbcorp")]))
    results.append(("short term not inside a longer word", scan("the ACME of design; acmeist", ["ACM"]) == []))
    results.append(("short term as a word is found", scan("joined ACM in 2019", ["ACM"]) == [(1, "ACM")]))
    results.append(("symbol-edged term found", scan("posted in #ops-room today", TERMS) == [(1, "#ops-room")]))
    results.append(("clean text passes", scan("Retry budgets cap load during outages.", TERMS) == []))
    for text, want in VOICE.items():
        got = " ".join(h["id"] + ("!" if h["level"] == "block" else "") for h in voice(text, RULES))
        results.append((f"voice {text!r}: wanted '{want}', got '{got}'", got == want))
    results.append(("voice: line number in a wrapped text", [h["line"] for h in voice("one\ntwo\nwe delve", RULES)] == [3]))
    ids = [r["id"] for r in RULES]
    results.append(("voice: every rule has its own id and a known level", len(ids) == len(set(ids)) and {r["level"] for r in RULES} == {"block", "note"}))
    results.append(("voice: what is only wordy never blocks", all(r["level"] == "note" for r in RULES if r.get("sign") is False)))
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "terms.txt").write_text("# comment line\nZorbcorp\n")
        (t / "draft.md").write_text("Line one.\nAt Zorbcorp we tried this.\n")
        (t / "clean.md").write_text("Nothing private here.\n")
        rc, out = run(["limits", str(t / "draft.md"), "--terms", str(t / "terms.txt")])
        results.append(("CLI: hit exits 1 with file:line", rc == 1 and "draft.md:2:" in out))
        rc, out = run(["limits", str(t / "clean.md"), "--terms", str(t / "terms.txt")])
        results.append(("CLI: clean exits 0", rc == 0 and out == ""))
        rc, _ = run(["limits", str(t / "draft.md"), "--terms", str(t / "missing.txt")])
        results.append(("CLI: no terms list warns, exits 0", rc == 0))
        (t / "dash.md").write_text("A retry \u2014 or two.\n")
        (t / "note.md").write_text("A robust estimator.\n")
        rc, out = run(["voice", str(t / "dash.md")])
        results.append(("CLI voice: a block exits 1 with file:line", rc == 1 and "dash.md:1: BLOCK P1" in out))
        rc, out = run(["voice", str(t / "note.md")])
        results.append(("CLI voice: a note exits 0 and is shown", rc == 0 and "note  V2" in out))
        terms = ["--terms", str(t / "terms.txt")]
        for name, want in (("draft.md", 1), ("dash.md", 1), ("note.md", 0), ("clean.md", 0)):
            rc, out = run(["all", str(t / name), *terms])
            results.append((f"CLI all: {name} exits {want}", rc == want))
    bad = [n for n, ok in results if not ok]
    for n in bad:
        print("FAILED:", n)
    print(f"{len(results) - len(bad)}/{len(results)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
