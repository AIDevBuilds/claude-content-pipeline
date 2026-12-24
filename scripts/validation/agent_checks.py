#!/usr/bin/env python3
"""Checks on staged agent files, run by scripts/pre-commit (G13, G14).

G13, pinned models: every staged `.claude/agents/<id>.md` names a full model ID in its
`model:` line (`claude-opus-5-5`, `claude-sonnet-5-5-20261001`), never an alias (`opus`,
`sonnet`) or `inherit`. A silent default-model change can't move an agent.

G14, eval gate: a staged agent file needs a fresh eval result. Fresh means a results file
under `evals/<id>/results/` or `evals/local/<id>/results/` contains the line
`agent-file-sha256: <hash>` for exactly the staged content. The eval runner writes that
line; print the hash to put in it with:
    python3 scripts/validation/agent_checks.py hash .claude/agents/<id>.md
An agent with no eval set yet (neither evals/<id>/ nor evals/local/<id>/) gets a warning,
not a refusal; its eval set is built before it carries real work.

    python3 scripts/validation/agent_checks.py staged        # what pre-commit runs
    python3 scripts/validation/agent_checks.py hash FILE     # the hash for a results file
"""
from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
AGENTS = ".claude/agents/"
FULL_ID = re.compile(r"^claude-[a-z]+-\d+(?:-\d+)*(?:-\d{8})?$")


def model_line(text: str) -> str | None:
    m = re.match(r"---\n(.*?)\n---", text, re.S)
    if not m:
        return None
    for line in m.group(1).splitlines():
        if line.startswith("model:"):
            return line.split(":", 1)[1].strip().strip("'\"")
    return None


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def has_fresh_result(agent_id: str, digest: str, repo: Path = REPO) -> bool | None:
    """True/False, or None when the agent has no eval set at all."""
    dirs = [repo / "evals" / agent_id, repo / "evals" / "local" / agent_id]
    if not any(d.is_dir() for d in dirs):
        return None
    needle = f"agent-file-sha256: {digest}"
    for d in dirs:
        for f in (d / "results").glob("*") if (d / "results").is_dir() else []:
            try:
                if needle in f.read_text(encoding="utf-8", errors="ignore"):
                    return True
            except OSError:
                continue
    return False


def check(files: dict[str, bytes], repo: Path = REPO) -> tuple[list[str], list[str]]:
    """files: staged path -> staged content. Returns (problems, warnings)."""
    problems, warnings = [], []
    for path, data in files.items():
        if not (path.startswith(AGENTS) and path.endswith(".md")):
            continue
        agent_id = Path(path).stem
        model = model_line(data.decode("utf-8", errors="ignore"))
        if not model or not FULL_ID.match(model):
            problems.append(f"{path}: model '{model or '(none)'}' is not a full model ID such as "
                            "claude-opus-5-5 (G13: pin the exact model)")
        fresh = has_fresh_result(agent_id, sha(data), repo)
        if fresh is False:
            problems.append(f"{path}: no eval result for this exact version (G14). Run its evals, then put "
                            f"'agent-file-sha256: {sha(data)}' in the results file")
        elif fresh is None:
            warnings.append(f"{path}: no eval set yet (evals/{agent_id}/ or evals/local/{agent_id}/); "
                            "build one before this agent carries real work (G14)")
    return problems, warnings


def staged() -> dict[str, bytes]:
    out = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"],
                         capture_output=True, text=True, check=True, cwd=REPO).stdout
    files = {}
    for p in filter(None, out.split("\0")):
        if p.startswith(AGENTS) and p.endswith(".md"):
            files[p] = subprocess.run(["git", "show", f":{p}"], capture_output=True, cwd=REPO).stdout
    return files


def main(argv: list[str]) -> int:
    if argv[:1] == ["hash"] and len(argv) == 2:
        print(sha(Path(argv[1]).read_bytes()))
        return 0
    if argv[:1] == ["staged"]:
        problems, warnings = check(staged())
        for w in warnings:
            print("warning: " + w, file=sys.stderr)
        for p in problems:
            print(p)
        return 1 if problems else 0
    print(__doc__.strip().splitlines()[0])
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
