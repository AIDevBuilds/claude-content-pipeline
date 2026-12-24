#!/usr/bin/env python3
"""Tests for scripts/schema_check.py and the schemas. Run with:  python3 tests/scripts/test_schema_check.py"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
from schema_check import problems  # noqa: E402

RECORD = json.loads((REPO / "schemas/record.schema.json").read_text(encoding="utf-8"))
OWNERS = json.loads((REPO / "schemas/owners.schema.json").read_text(encoding="utf-8"))
GOOD = {"type": "short", "number": 12, "title": "A title", "status": "published", "date": "2026-12-29", "link": "https://example.com/s", "target": None, "related": []}
res = []


def ok(name, good, why=""): res.append(bool(good)); good or print(f"FAILED: {name} {str(why)[:300]}")


def record(**change): return problems({**GOOD, **change}, RECORD)


ok("a complete record", record() == [], record())
ok("unknown facts are null", record(number=None, title=None, date=None, link=None) == [])
for name, change, has in (("another type", {"type": "tweet"}, "allowed: article"), ("a guess instead of null", {"date": "unknown"}, "doesn't fit"), ("a link without https", {"link": "youtu.be/x"}, "doesn't fit"),
                          ("a number as text", {"number": "12"}, "not integer"), ("true is no number", {"number": True}, "not integer"), ("a misspelled field", {"staus": "x"}, "staus is not an allowed field"),
                          ("a related piece that isn't text", {"related": [3]}, "related[0]"), ("a tag that isn't text", {"tags": {"hook": 1}}, "tags.hook")):
    ok(f"refused: {name}", any(has in p for p in record(**change)), record(**change))
ok("a missing field is named", "link is missing" in problems({k: v for k, v in GOOD.items() if k != "link"}, RECORD))
ok("a list instead of a record", problems([], RECORD) != [])
ok("owners: one agent or several", problems({"owners": {"a/*": "writer", "b/*": ["writer", "scout"]}}, OWNERS) == [])
ok("owners: an empty name", problems({"owners": {"a/*": ""}}, OWNERS) != [] and problems({"owners": {"a/*": ["Writer X"]}}, OWNERS) != [])
try: problems(1, {"minimum": 3}); ok("an unknown schema word is refused", False)
except ValueError as e: ok("an unknown schema word is refused", "minimum" in str(e))
try: problems(1, {"type": "number"}); ok("an unknown type is refused", False)
except ValueError as e: ok("an unknown type is refused", "number" in str(e))
print(f"{sum(res)}/{len(res)} passed")
sys.exit(not all(res))
