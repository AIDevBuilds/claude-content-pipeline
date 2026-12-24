#!/usr/bin/env python3
"""Tests for thumb_spec.py. Run with: python3 test_thumb_spec.py"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from thumb_spec import expand  # noqa: E402


def main():
    res = []
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "a.thumb.json"

        def go(spec, *more):
            f.write_text(spec if isinstance(spec, str) else json.dumps(spec))
            try:
                return expand(["--spec", str(f), *more])
            except SystemExit as e:
                return str(e.code)
        res.append(("no spec: arguments stay as they are", expand(["--video", "01"]) == ["--video", "01"]))
        res.append(("keys become options", go({"video": "01", "active_tool": "Redis"}) == ["--video=01", "--active-tool=Redis"]))
        res.append(("a line break becomes the \\n the script expects", go({"title": "STALE\nREADS"}) == ["--title=STALE\\nREADS"]))
        res.append(("a list becomes commas", go({"tools": ["Redis", "Python"]}) == ["--tools=Redis,Python"]))
        res.append(("a value that starts with a dash is still a value", go({"code": "-x"}) == ["--code=-x"]))
        res.append(("options on the command line come last, so they win", go({"video": "01"}, "--video", "02") == ["--video=01", "--video", "02"]))
        res.append(("an unknown key is refused", "colour" in go({"colour": "red"})))
        res.append(("the output path can't come from the spec", "output" in go({"output": "/etc/x.png"})))
        res.append(("broken JSON is refused", "not valid JSON" in go("{")))
    for n, ok in res:
        if not ok:
            print("FAILED:", n)
    print(f"{sum(ok for _, ok in res)}/{len(res)} passed")
    return not all(ok for _, ok in res)


if __name__ == "__main__":
    sys.exit(main())
