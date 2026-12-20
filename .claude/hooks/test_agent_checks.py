#!/usr/bin/env python3
"""Tests for scripts/agent_checks.py (G13, G14). Run with:  python3 .claude/hooks/test_agent_checks.py

Lives with the hook tests so CI and setup-github.sh run it in the same loop."""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "scripts"))
from agent_checks import check, sha  # noqa: E402


def agent(model: str) -> bytes:
    return f"---\nname: reviewer\ndescription: x\nmodel: {model}\n---\n\nBody.\n".encode()


def main() -> int:
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / "private" / "evals" / "reviewer" / "results").mkdir(parents=True)
        good = agent("claude-opus-5-5")
        (repo / "private" / "evals" / "reviewer" / "results" / "2026-12-20.md").write_text(
            f"# run\nagent-file-sha256: {sha(good)}\n0 false PASS\n")

        def probs(files):
            return check(files, repo)

        p, w = probs({".claude/agents/reviewer.md": good})
        results.append(("pinned model + matching result passes", not p and not w))
        p, _ = probs({".claude/agents/reviewer.md": agent("opus")})
        results.append(("alias 'opus' refused", any("G13" in x for x in p)))
        p, _ = probs({".claude/agents/reviewer.md": agent("inherit")})
        results.append(("'inherit' refused", any("G13" in x for x in p)))
        p, _ = probs({".claude/agents/reviewer.md": agent("claude-sonnet-5-5-20261001")})
        results.append(("dated full ID accepted for G13", not any("G13" in x for x in p)))
        results.append(("changed file without a result refused (G14)", any("G14" in x for x in p)))
        p, w = probs({".claude/agents/writer.md": agent("claude-opus-5-5")})
        results.append(("no eval set: warning, not refusal", not p and any("no eval set" in x for x in w)))
        p, w = probs({".claude/skills/x/SKILL.md": b"model: opus", "README.md": b"x"})
        results.append(("non-agent files ignored", not p and not w))
        p, _ = probs({".claude/agents/reviewer.md": b"no frontmatter"})
        results.append(("missing model line refused", any("(none)" in x for x in p)))
    bad = [n for n, ok in results if not ok]
    for n in bad:
        print("FAILED:", n)
    print(f"{len(results) - len(bad)}/{len(results)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
