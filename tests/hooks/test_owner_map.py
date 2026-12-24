#!/usr/bin/env python3
"""Tests for owner_map.py. Run with:  python3 tests/hooks/test_owner_map.py"""

import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".claude" / "hooks"))
from owner_map import decide  # noqa: E402

MAP = {"owners": {
    "content/tracking/lessons.md": "memory-manager",
    "private/planning/plan/*": "operator",
    "private/planning/pending.md": "main",
    "private/planning/backlog/post-ideas.md": ["memory-manager", "scout"],
    ".claude/*": "owner-only",
}}


def call(tool, agent=None, **tin):
    p = {"tool_name": tool, "tool_input": tin}
    if agent:
        p["agent_id"] = "a1"
        p["agent_type"] = agent
    return p


def alone(tool, agent, **tin):
    """An agent started by itself with `claude -p --agent`: agent_type, but no agent_id."""
    return {"tool_name": tool, "tool_input": tin, "agent_type": agent}


BLOCK = [
    call("Write", "writer", file_path="content/tracking/lessons.md", content="x"),
    call("Edit", "content-pipeline:writer", file_path="content/tracking/lessons.md"),
    call("Write", "memory-manager", file_path="private/planning/plan/plan.json"),
    call("Edit", "operator", file_path="private/planning/pending.md"),
    call("Write", "memory-manager", file_path=".claude/rules/core.md"),
    call("Bash", "writer", command="echo row >> content/tracking/lessons.md"),
    call("Bash", "writer", command="cp new.md content/tracking/lessons.md"),
    call("Bash", "writer", command="printf x | tee -a content/tracking/lessons.md"),
    call("Bash", "writer", command="sed -i '' 's/a/b/' content/tracking/lessons.md"),
    call("Write", "seo", file_path="{BASE}/content/tracking/lessons.md"),
    alone("Write", "writer", file_path="content/tracking/lessons.md", content="x"),
    alone("Write", "memory-manager", file_path=".claude/rules/core.md"),
]
PASS = [
    call("Write", "memory-manager", file_path="content/tracking/lessons.md"),
    call("Write", "content-pipeline:memory-manager", file_path="content/tracking/lessons.md"),
    call("Write", "operator", file_path="private/planning/plan/plan.json"),
    call("Edit", "scout", file_path="private/planning/backlog/post-ideas.md"),
    call("Write", "writer", file_path="content/active/article-x/draft.md"),
    call("Write", None, file_path="content/tracking/lessons.md"),
    call("Edit", None, file_path=".claude/rules/core.md"),
    call("Read", "writer", file_path="content/tracking/lessons.md"),
    call("Bash", "writer", command="cat content/tracking/lessons.md > /tmp/l.md"),
    call("Bash", "writer", command="python3 x.py 2>&1 | tail -3"),
    alone("Write", "writer", file_path="content/active/article-x/draft.md"),
    alone("Write", "memory-manager", file_path="content/tracking/lessons.md"),
]


def main() -> int:
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        mp = base / "owners.json"
        mp.write_text(json.dumps(MAP))
        os.environ["CLAUDE_PROJECT_DIR"] = str(base)
        for p in BLOCK + PASS:
            if "file_path" in p["tool_input"]:
                p["tool_input"]["file_path"] = p["tool_input"]["file_path"].replace("{BASE}", str(base))
        for p in BLOCK:
            if not decide(p, mp):
                print("NOT REFUSED:", p)
                bad += 1
        for p in PASS:
            if decide(p, mp):
                print("WRONGLY REFUSED:", p, decide(p, mp))
                bad += 1
        # No map: no opinion, even for the BLOCK cases.
        for p in BLOCK:
            if decide(p, base / "missing.json"):
                print("REFUSED WITHOUT A MAP:", p)
                bad += 1
    total = 2 * len(BLOCK) + len(PASS)
    print(f"{total - bad}/{total} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
