#!/usr/bin/env python3
"""Tests for guard_plugin_cache.py. Run with:  python3 tests/hooks/test_guard_plugin_cache.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".claude" / "hooks"))
from guard_plugin_cache import decide  # noqa: E402

CACHE = "~/.claude/plugins/cache/aidevbuilds/dev/0.1.0/skills/create-pr/SKILL.md"


def tool(name: str, **tin) -> dict:
    return {"tool_name": name, "tool_input": tin}


MUST_BLOCK = [
    tool("Edit", file_path=CACHE, old_string="a", new_string="b"),
    tool("Write", file_path=str(Path(CACHE).expanduser()), content="x"),
    tool("MultiEdit", file_path="/srv/u/.claude/plugins/marketplaces/aidevbuilds/README.md"),
    tool("NotebookEdit", notebook_path="~/.claude/plugins/cache/x/y/1.0/n.ipynb"),
    tool("Bash", command=f"sed -i '' 's/a/b/' {CACHE}"),
    tool("Bash", command=f"echo hi >> {CACHE}"),
    tool("Bash", command=f"cp fixed.md {CACHE}"),
    tool("Bash", command=f"cd /tmp && mv x.md {CACHE}"),
    tool("Bash", command=f"echo x | tee {CACHE}"),
    tool("Bash", command="rm -rf ~/.claude/plugins/cache/aidevbuilds"),
    tool("Bash", command=f"python3 -c \"open('{CACHE}','w').write('x')\""),
]

MUST_PASS = [
    tool("Edit", file_path="/tmp/project/.claude/skills/create-pr/SKILL.md"),
    tool("Write", file_path="~/code/skills/plugins/dev/skills/create-pr/SKILL.md", content="x"),
    tool("Edit", file_path="~/.claude/settings.json"),
    tool("Read", file_path=CACHE),
    tool("Bash", command=f"cat {CACHE}"),
    tool("Bash", command="ls ~/.claude/plugins/cache/aidevbuilds/dev"),
    tool("Bash", command=f"diff {CACHE} ~/code/skills/plugins/dev/skills/create-pr/SKILL.md"),
    tool("Bash", command="cp a.md b.md"),
    tool("Bash", command="gh pr create --body 'refuses edits on ~/.claude/plugins/cache' 2>&1 | grep -v x"),
    tool("Bash", command="git commit -m 'guard for .claude/plugins/marketplaces' > /dev/null"),
    tool("Bash", command=f"cat {CACHE} > /tmp/copy.md"),
]


def main() -> int:
    bad = 0
    for p in MUST_BLOCK:
        if not decide(p):
            print("NOT BLOCKED:", p)
            bad += 1
    for p in MUST_PASS:
        if decide(p):
            print("WRONGLY BLOCKED:", p)
            bad += 1
    total = len(MUST_BLOCK) + len(MUST_PASS)
    print(f"{total - bad}/{total} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
