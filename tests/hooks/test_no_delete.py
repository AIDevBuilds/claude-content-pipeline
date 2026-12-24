#!/usr/bin/env python3
"""Tests for no_delete.py and scripts/trash.py. Run with:  python3 tests/hooks/test_no_delete.py"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[2] / ".claude" / "hooks"
sys.path.insert(0, str(HERE))
from no_delete import decide  # noqa: E402

SCRATCH = "/private/tmp/claude-501/s/abc/scratchpad"


def bash(cmd: str, agent: bool = False) -> dict:
    p = {"tool_name": "Bash", "tool_input": {"command": cmd}, "scratchpad_dir": SCRATCH}
    if agent:
        p.update(agent_id="a1", agent_type="memory-manager")
    return p


BLOCK = [
    "rm content/active/draft.md",
    "rm -rf content/published",
    "rm -f private/planning/pending.md",
    "rmdir content/active/short-x",
    "unlink notes.md",
    "find content -name '*.png' -delete",
    "find . -name '*.md' -exec rm {} +",
    "cd content && rm draft.md",
    "rm $UNKNOWN_VAR_XYZ/x",
    "rm -rf $(pwd)/content",
    "rm content/active/*.md",
    "rm -rf ~/Documents",
    "python3 -c \"import os; os.remove('content/active/draft.md')\"",
    "python3 -c \"import shutil; shutil.rmtree('content/published')\"",
    "rm content/.cache/x private/notes.md",
    "rm -rf /tmp/other",
    "rm",
]
PASS = [
    f"rm -rf {SCRATCH}/devtest",
    f"T={SCRATCH}/x; rm -rf $T",
    f"T={SCRATCH}/x && mkdir -p $T && rm -rf ${{T}}/sub",
    "rm -rf /private/tmp/claude-501/s/other-session/x",
    "rm -rf content/.cache/hyperframes-trial",
    "rm -rf content/.cache/*",
    "rm -f private/team/STOP",
    "find . -name __pycache__ -exec rm -rf {} +".replace("find . ", "find .claude/hooks/__pycache__ "),
    "rm .DS_Store content/active/.DS_Store",
    "python3 scripts/trash.py content/active/draft.md",
    "echo 'rm -rf content' > notes.txt",
    "git rm --cached x.md",
    "ls -la content",
]


def trash_test() -> int:
    """scripts/trash.py moves a file into private/trash/<date>/ keeping its relative path."""
    repo = HERE.parent.parent
    with tempfile.TemporaryDirectory(dir=repo / "content" if (repo / "content").is_dir() else None) as tmp:
        f = Path(tmp) / "victim.txt"
        f.write_text("x")
        run = subprocess.run([sys.executable, str(repo / "scripts" / "trash.py"), str(f)],
                             capture_output=True, text=True)
        moved = [l.split(" -> ")[-1] for l in run.stdout.splitlines() if l.startswith("trashed:")]
        ok = run.returncode == 0 and not f.exists() and moved and (repo / moved[0]).is_file()
        if ok:
            dest = repo / moved[0]
            dest.unlink()  # test cleanup of the test's own file
            for d in list(dest.parents)[: len(Path(moved[0]).parts) - 3]:
                try:
                    d.rmdir()
                except OSError:
                    break
        else:
            print("TRASH FAILED:", run.stdout, run.stderr)
        return 0 if ok else 1


def main() -> int:
    bad = 0
    os.environ["CLAUDE_PROJECT_DIR"] = "/srv/repo"
    for c in BLOCK:
        for agent in (False, True):
            if not decide(bash(c, agent)):
                print("NOT REFUSED:", c)
                bad += 1
    for c in PASS:
        for agent in (False, True):
            if decide(bash(c, agent)):
                print("WRONGLY REFUSED:", c, decide(bash(c, agent)))
                bad += 1
    bad += trash_test()
    total = 2 * (len(BLOCK) + len(PASS)) + 1
    print(f"{total - bad}/{total} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
