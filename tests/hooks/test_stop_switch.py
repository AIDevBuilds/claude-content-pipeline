#!/usr/bin/env python3
"""Tests for stop_switch.py. Run with:  python3 tests/hooks/test_stop_switch.py"""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".claude" / "hooks"))
from stop_switch import decide  # noqa: E402


def call(tool: str, agent: bool = False, **tin) -> dict:
    p = {"tool_name": tool, "tool_input": tin}
    if agent:
        p["agent_id"] = "a123"
        p["agent_type"] = "writer"
    return p


# With STOP on.
BLOCK = [
    call("Read", agent=True, file_path="x.md"),
    call("Bash", agent=True, command="rm private/team/STOP"),
    call("Write", file_path="content/active/article-x/draft.md", content="x"),
    call("Edit", file_path="a.md"),
    call("Agent", prompt="write the post"),
    call("Bash", command="ls"),
    call("Bash", command="rm private/team/STOP && git push"),
    call("Bash", command="rm -rf private/team"),
    call("mcp__claude_ai_ElevenLabs_2__creative_generate_speech", text="hi"),
    call("WebFetch", url="https://example.com"),
    # An agent started by itself (claude -p --agent) has agent_type but no agent_id.
    dict(call("Read", file_path="x.md"), agent_type="writer"),
    dict(call("Bash", command="rm private/team/STOP"), agent_type="writer"),
]
PASS = [
    call("Read", file_path="private/team/STOP"),
    call("Grep", pattern="x"),
    call("Glob", pattern="*.md"),
    call("Bash", command="rm private/team/STOP"),
    call("Bash", command="rm -f private/team/STOP"),
    call("Bash", command='rm "$CLAUDE_PROJECT_DIR/private/team/STOP"'),
]


def main() -> int:
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        stop = Path(tmp) / "private" / "team" / "STOP"
        # STOP off: nothing is refused, subagents included.
        for p in BLOCK + PASS:
            if decide(p, stop):
                print("REFUSED WITH STOP OFF:", p)
                bad += 1
        stop.parent.mkdir(parents=True)
        stop.write_text("")
        for p in BLOCK:
            if not decide(p, stop):
                print("NOT REFUSED:", p)
                bad += 1
        for p in PASS:
            if decide(p, stop):
                print("WRONGLY REFUSED:", p)
                bad += 1
    total = 2 * len(BLOCK) + 2 * len(PASS)
    print(f"{total - bad}/{total} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
