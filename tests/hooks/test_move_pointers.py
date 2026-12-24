#!/usr/bin/env python3
"""Tests for move_pointers.py. Run with:  python3 tests/hooks/test_move_pointers.py"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[2] / ".claude" / "hooks"
sys.path.insert(0, str(HERE))
from move_pointers import memory_dir, note  # noqa: E402

FILES = {
    ".gitignore": "private/\nworkspace/\n",
    "README.md": "See docs/old.md\n",
    "docs/new.md": "x\n",
    "private/plan.md": "# Plan\nRead docs/old.md first\n",
    "private/abs.md": "open {BASE}/docs/old.md or ./docs/old.md\n",
    "private/near.md": "docs/old.md.bak, docs/old.mdx, other/docs/old.md, docs/old-er.md\n",
    "private/cmd.md": "run x 2>&1 | tail, or y > log.txt 2>/dev/null\n",
    "trash/2026-01-01/x.md": "docs/old.md\n",
    "trash/2026-01-01/docs/old.md": "x\n",
    "private/prose.md": "words such as it, listed and lines\n",
    "private/secrets/x.md": "docs/old.md\n",
    "private/api-token.json": '"docs/old.md"\n',
    "workspace/archive/a/x.md": "docs/old.md\n",
    "workspace/archive/a/one.png": "x",
    "workspace/archive/a/two.png": "x",
    "workspace/seo.md": "![a](workspace/images/one.png)\nfolder workspace/drafts/ here\n",
    "workspace/kept/x.md": "x\n",
}


def main() -> int:
    bad = total = 0
    with tempfile.TemporaryDirectory() as tmp:
        base, mem = Path(tmp).resolve() / "repo", Path(tmp).resolve() / "mem"
        for rel, text in FILES.items():
            p = base / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text.replace("{BASE}", str(base)))
        os.environ["CLAUDE_PROJECT_DIR"] = str(base)
        mem.mkdir()
        (mem / "note.md").write_text("the guide is `docs/old.md`.\n")
        subprocess.run(["git", "init", "-q"], cwd=base, check=True)
        subprocess.run(["git", "add", "."], cwd=base, check=True)

        def run(cmd, cwd=None, tool="Bash"):
            return note({"tool_name": tool, "tool_input": {"command": cmd}, "cwd": str(cwd or base)}, mem) or ""

        live = ["private/plan.md:2", "private/abs.md:1", "memory/note.md:1"]
        never = ["cmd.md", "2>", "near.md", "README.md", "trash/", "secrets", "api-token", "archive/"]
        cases = [
            ("git mv", run("git mv docs/old.md docs/new.md"), live, never),
            ("mv, later step fails", run("mv docs/old.md docs/new.md && false"), live, never),
            ("after cd", run("cd docs && mv old.md new.md"), live, never),
            ("from a subfolder", run("mv old.md new.md", base / "docs"), live, never),
            ("cwd already changed by cd", run("cd docs && mv old.md new.md", base / "docs"), live, never),
            ("git -C", run(f"git -C {base} mv docs/old.md docs/new.md"), live, never),
            ("absolute path, flag", run(f"mv -n {base}/docs/old.md {base}/docs/new.md"), live, never),
            ("trash.py", run("python3 scripts/file-management/trash.py docs/old.md"), live, never),
            ("trash.py, 2>&1", run("python3 scripts/file-management/trash.py docs/old.md 2>&1 | tail -2"), live, never),
            ("real move after a heredoc", run("cat > n.txt <<EOF\nhello\nEOF\nmv docs/old.md docs/new.md"), live, never),
            ("mv, 2>&1", run("mv docs/old.md docs/new.md 2>&1"), live, never),
            ("mv, 2>/dev/null", run("mv docs/old.md docs/new.md 2>/dev/null"), live, never),
            ("mv, 2> file", run("mv docs/old.md docs/new.md 2> log.txt"), live, never + ["log.txt"]),
            ("mv, >> file 2>&1", run("mv docs/old.md docs/new.md >>log.txt 2>&1"), live, never + ["log.txt"]),
            ("mv, &>/dev/null", run("mv docs/old.md docs/new.md &>/dev/null"), live, never),
            ("redirect first", run("mv 2>/dev/null docs/old.md docs/new.md"), live, never),
            ("glob into archive", run("mv workspace/images/*.png workspace/archive/a/"),
             ["workspace/seo.md:1"], ["seo.md:2"]),
            ("folder", run("mv workspace/drafts workspace/kept"), ["workspace/seo.md:2"], ["seo.md:1"]),
        ]
        for name, got, want, unwanted in cases:
            total += 1
            missing = [w for w in want if w not in got]
            extra = [u for u in unwanted if u in got]
            if missing or extra:
                bad += 1
                print(f"FAIL {name}: missing {missing}, unwanted {extra}\n{got}")

        silent = [
            ("move did not happen", run("mv docs/new.md docs/other.md")),
            ("prose after trash.py", run("scripts/file-management/trash.py it listed lines")),
            ("move only in a heredoc", run("cat > n.txt <<'EOF'\nmv docs/old.md docs/new.md\nscripts/trash.py docs/old.md\nEOF\ntrue")),
            ("destination missing", run("mv docs/old.md docs/nowhere.md")),
            ("nobody points at it", run("mv docs/unknown.md docs/new.md")),
            ("no move", run("cat docs/old.md")),
            ("variable path", run('mv "$X" docs/new.md')),
            ("other tool", run("mv docs/old.md docs/new.md", tool="Write")),
            ("outside the project", run("mv /tmp/nope-old.md docs/new.md")),
            ("mv only mentioned", run("echo mv docs/old.md docs/new.md")),
        ]
        for name, got in silent:
            total += 1
            if got:
                bad += 1
                print(f"FAIL {name}: expected silence, got\n{got}")

        # The real program: valid JSON for the event it was called with, and silence on bad input.
        def program(raw):
            return subprocess.run([sys.executable, str(HERE / "move_pointers.py")], input=raw, text=True,
                                  capture_output=True)

        for event in ("PostToolUse", "PostToolUseFailure"):
            total += 1
            r = program(json.dumps({"hook_event_name": event, "tool_name": "Bash", "cwd": str(base),
                                    "tool_input": {"command": "mv docs/old.md docs/new.md"}}))
            out = json.loads(r.stdout or "{}").get("hookSpecificOutput", {})
            if (r.returncode or out.get("hookEventName") != event
                    or "private/plan.md:2" not in out.get("additionalContext", "") or "first" in r.stdout):
                bad += 1
                print(f"FAIL {event}: {r.returncode} {r.stdout} {r.stderr}")
        for raw in ("", "not json", "[]", '{"tool_name": "Bash", "tool_input": {"command": "mv \'a b"}}'):
            total += 1
            r = program(raw)
            if r.returncode or r.stdout or r.stderr:
                bad += 1
                print(f"FAIL bad input {raw!r}: {r.returncode} {r.stdout} {r.stderr}")
        total += 1
        if memory_dir(Path("/srv/a/my_repo.x"), Path("/h")).as_posix() != "/h/.claude/projects/-srv-a-my-repo-x/memory":
            bad += 1
            print("FAIL memory_dir")
    print(f"{total - bad}/{total} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
