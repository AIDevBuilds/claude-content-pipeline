#!/usr/bin/env python3
"""Tests for scripts/checks.py limits (G25). Run with:  python3 .claude/hooks/test_checks.py

Uses its own planted terms; the real private list is never read here."""

import io
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "scripts"))
from checks import main as checks_main, scan  # noqa: E402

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
    bad = [n for n, ok in results if not ok]
    for n in bad:
        print("FAILED:", n)
    print(f"{len(results) - len(bad)}/{len(results)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
