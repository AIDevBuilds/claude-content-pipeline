---
paths:
  - ".claude/skills/**"
  - ".claude/agents/**"
---

# Skills and agents

Write or trim one with the `agent-forge` skill; prove a changed skill with `prove-skill`.

Skill folders are self-contained: each bundles its own code and assets so it can
be copied into `~/.claude/skills/` and still work. Inside a skill: `SKILL.md`,
`scripts/` (code that runs), `references/` (docs loaded on demand), `assets/` (fonts,
icons, templates used in output), `examples/` (generic samples). Nothing is written
into a skill folder at runtime: generated output and render scratch go under
`blog-data/` or `video-data/` (scratch in `video-data/.cache/`, safe to delete), and
personal files go in `private/`. Scripts prefer the repo's `.venv` and fall back to
system `python3`.

- After changing `copy-reviewer`, the review loops that call it, or its model, run
  the evals in `evals/copy-reviewer/` (see its README) and report the result. Zero
  false PASS is required.
