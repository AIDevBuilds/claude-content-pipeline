#!/usr/bin/env python3
"""Tests for scripts/file-management/content_index.py, on made-up folders."""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/file-management"))
import content_index as ci  # noqa: E402

res = []


def ok(name, good, why=""): res.append(bool(good)); good or print(f"FAILED: {name} {str(why)[:300]}")


with tempfile.TemporaryDirectory() as t:
    root = Path(t); c = root / "workspace"

    def go(*args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out): rc = ci.main(list(args), root=root)
        return rc, out.getvalue()

    def put(where, **rec):
        (c / where).mkdir(parents=True, exist_ok=True)
        if rec: (c / where / "manifest.json").write_text(json.dumps({"link": None, "related": [], **rec}))
    ok("no content folder is not a pass", go()[0] == 2)
    put("published/shorts/2026-12-11-a", type="short", number=10, title="A | B", status="published", date="2026-12-11", link=None)
    put("published/shorts/2026-12-16-b", type="short", number=11, title="Newer", status="published", date="2026-12-16", link="https://example.com/b")
    put("active/article-c", type="article", title="In work", status="active", date=None)
    (c / "published" / "x").mkdir(); (c / "published" / "x" / "README.md").write_text("x")
    ok("check before the list exists fails", go("--check")[0] == 1)
    rc, out = go(); s = (c / "index.md").read_text()
    ok("all fine", rc == 0 and "3 pieces" in out, out)
    ok("newest first, with links to the folders", s.index("Newer") < s.index("A \\| B") and "(published/shorts/2026-12-16-b/)" in s, s)
    ok("an unknown link is called missing", "| A \\| B | missing |" in s, s)
    ok("check passes on a fresh list", go("--check")[0] == 0)
    put("published/x/2026-12-01-d"); rc, out = go()
    ok("a folder without a record is named, and still listed", rc == 1 and "published/x/2026-12-01-d: no readable" in out and "2026-12-01-d" in (c / "index.md").read_text(), out)
    put("published/x/2026-12-01-d", type="linkedin", title="D", status="active", date="2026-12-02"); rc, out = go()
    ok("a record that contradicts its folder is named", rc == 1 and out.count("LOOK") == 3, out)
    put("published/x/2026-12-01-d", type="x", title="D", status="published", date="2026-12-01", colour="red"); rc, out = go()
    ok("a field that isn't in the schema is named", rc == 1 and "colour is not an allowed field" in out, out)
print(f"{sum(res)}/{len(res)} passed")
sys.exit(not all(res))
