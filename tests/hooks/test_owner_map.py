#!/usr/bin/env python3
"""Tests for owner_map.py. Run with:  python3 tests/hooks/test_owner_map.py"""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".claude" / "hooks"))
from owner_map import OWNERS, decide  # noqa: E402

AGENTS = Path(__file__).resolve().parents[2] / ".claude" / "agents"
PIECE = "workspace/active/article-x"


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
    *(call("Write", "writer", file_path=f) for f in (
        "knowledge/preferences/profile.md", "config.json", "CLAUDE.md", "CLAUDE.local.md", ".claude/rules/core.md",
        ".claude/agents/writer.md", ".claude/hooks/owner_map.py", "scripts/pre-commit", "config/STOP",
        "knowledge/lessons-learned/content-lessons.md", "new-file.md", PIECE + "/manifest.json", PIECE + "/state.json", PIECE + "/brief.md",
        PIECE + "/draft.md", PIECE + "/tasks/06-write.in.json", PIECE + "/drafts/review-1.json", PIECE + "/research/research-brief.md", PIECE + "/../../tracking/lessons.md")),
    call("Edit", "content-pipeline:writer", file_path="config.json"),
    call("Write", "general-purpose", file_path=PIECE + "/drafts/draft.md"),
    call("Write", "copy-reviewer", file_path=PIECE + "/drafts/draft.md"),
    call("Write", "researcher", file_path=PIECE + "/drafts/draft.md"),
    call("Write", "writer", file_path="~/.claude/settings.json"),
    call("Bash", "writer", command="echo row >> knowledge/lessons-learned/content-lessons.md"),
    call("Bash", "writer", command="cp new.md knowledge/preferences/profile.md"),
    call("Bash", "writer", command="printf x | tee -a CLAUDE.md"),
    call("Bash", "writer", command="sed -i '' 's/a/b/' config.json"),
    alone("Write", "writer", file_path="config.json"),
]
PASS = [
    call("Write", "writer", file_path=PIECE + "/drafts/draft.md"),
    call("Write", "writer", file_path="{BASE}/" + PIECE + "/artifacts/seo-and-publish.md"),
    call("Write", "researcher", file_path=PIECE + "/research/research-brief.md"),
    call("Edit", "scout", file_path="workspace/backlog/post-ideas.md"),
    call("Write", "designer", file_path=PIECE + "/working-files/cover.svg"),
    call("Write", "editor", file_path="workspace/active/short-x/working-files/x.voice.json"),
    call("Write", "strategist", file_path="workspace/planning/month-plan-2027-01.md"),
    call("Write", "writer", file_path="/tmp/scratch.md"),
    call("Write", None, file_path="knowledge/preferences/profile.md"),
    call("Edit", None, file_path=".claude/rules/core.md"),
    call("Read", "writer", file_path="config.json"),
    call("Bash", "writer", command="cat config.json > /tmp/l.md"),
    call("Bash", "writer", command="python3 x.py 2>&1 | tail -3"),
    alone("Write", "writer", file_path=PIECE + "/drafts/draft.md"),
]


def main() -> int:
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve() / "repo"
        os.environ["CLAUDE_PROJECT_DIR"] = str(base)
        for p in BLOCK + PASS:
            if "file_path" in p["tool_input"]:
                p["tool_input"]["file_path"] = p["tool_input"]["file_path"].replace("{BASE}", str(base))
        for p in BLOCK:
            if not decide(p):
                print("NOT REFUSED:", p)
                bad += 1
        for p in PASS:
            if decide(p):
                print("WRONGLY REFUSED:", p, decide(p))
                bad += 1
    unknown = [a for a in OWNERS if not (AGENTS / f"{a}.md").is_file()]
    if unknown:
        print("NO SUCH AGENT:", unknown)
        bad += 1
    total = len(BLOCK) + len(PASS) + 1
    print(f"{total - bad}/{total} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
