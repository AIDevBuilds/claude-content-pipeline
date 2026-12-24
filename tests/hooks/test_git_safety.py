#!/usr/bin/env python3
"""Tests for git_safety.py. Run with:  python3 tests/hooks/test_git_safety.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".claude" / "hooks"))
from git_safety import decide  # noqa: E402


def bash(cmd: str, agent: bool = False) -> dict:
    p = {"tool_name": "Bash", "tool_input": {"command": cmd}}
    if agent:
        p.update(agent_id="a1", agent_type="writer")
    return p


# Refused for everyone, main session included.
BLOCK_ALL = [
    "git commit --no-verify -m x",
    "git commit -nm x",
    "git commit -am x -n",
    "git -c commit.gpgsign=false commit -m x",
    "git commit --no-gpg-sign -m x",
    "git -c core.hooksPath=/dev/null commit -m x",
    "git push --force origin main",
    "git push -f origin master",
    "git push origin +main",
    "git push --force-with-lease origin main",
    "git push origin :main",
    "git push origin --delete main",
    "git branch -D main",
    "cd repo && git -C . push -f origin main",
    "git push --no-verify origin feature",
]
# Refused for subagents only.
BLOCK_AGENT = [
    "git commit -m x",
    "git add -A",
    "git push origin feature",
    "git merge feature",
    "git rebase main",
    "git reset --hard HEAD~1",
    "git checkout main",
    "git switch -c x",
    "git stash",
    "git tag v1",
    "git clean -fd",
    "git restore a.md",
    "git branch new-branch",
    "git -C repo commit -m x",
    "git status && git commit -m x",
    "gh pr create --title x --body y",
    "gh pr merge 5 --merge",
    "gh repo edit --description x",
    "gh release create v1",
    "gh api -X POST repos/o/r/issues",
    "gh api repos/o/r/issues -f title=x",
]
# Allowed for everyone.
PASS = [
    "git status",
    "git diff --stat",
    "git log --oneline -5",
    "git show HEAD",
    "git -C repo log -1",
    "git branch",
    "git branch --show-current",
    "git branch -a",
    "git config --get user.name",
    "git remote -v",
    "git rev-parse HEAD",
    "gh pr view 5",
    "gh pr checks 5",
    "gh api repos/o/r/commits/main",
    "echo 'git commit --no-verify' > notes.md",
    "python3 x.py",
]
# Allowed in the main session (the owner's own work).
PASS_MAIN = [
    "git commit -m x",
    "git push origin feature",
    "git push --force-with-lease origin feature",
    "git rebase origin/main",
    "gh pr create --title x --body y",
]


def main() -> int:
    bad, total = 0, 0
    for c in BLOCK_ALL:
        for agent in (False, True):
            total += 1
            if not decide(bash(c, agent)):
                print("NOT REFUSED:", c, "agent" if agent else "main")
                bad += 1
    for c in BLOCK_AGENT:
        total += 1
        if not decide(bash(c, True)):
            print("NOT REFUSED (agent):", c)
            bad += 1
        total += 1
        alone = dict(bash(c), agent_type="writer")  # claude -p --agent: no agent_id
        if not decide(alone):
            print("NOT REFUSED (agent running alone):", c)
            bad += 1
    for c in PASS:
        for agent in (False, True):
            total += 1
            if decide(bash(c, agent)):
                print("WRONGLY REFUSED:", c, "agent" if agent else "main", decide(bash(c, agent)))
                bad += 1
    for c in PASS_MAIN:
        total += 1
        if decide(bash(c)):
            print("WRONGLY REFUSED (main):", c, decide(bash(c)))
            bad += 1
    print(f"{total - bad}/{total} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
