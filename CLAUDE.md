# Repository guide

A content pipeline for a technical blog and YouTube channel, built as Claude Code
agents and skills. There is no application to run: the deliverables are markdown
files and images under `content/`.

## Hard rules

**Never read credentials.** Do not open `.env`, SSH keys, cloud credential files,
`.npmrc`/`.pypirc`, or anything under a `secrets/` directory — not with Read, not
with `cat`/`head`/`grep`, not through a Python one-liner, not to "just check the
format". This is enforced by `permissions.deny` and a `PreToolUse` hook in
`.claude/settings.json`, but treat it as a rule you follow rather than a fence you
test. If you need to know whether a variable is set, check the environment without
opening the file: `[ -n "$YOUTUBE_API_KEY" ] && echo set`. The committed
`.env.example` is readable and documents the expected shape.

**Never hardcode identity.** Brand name, author details, channel URLs, handles,
series names, and brand colours all live in `config.json` at the repo root. Read
them from there. If a value is missing, say so rather than inventing one — a
plausible-looking invented URL is worse than an explicit gap. This repo is public
and other people run it with their own `config.json`.

**Respect content limits.** `contentLimits.files` in config lists the author's own
rule files (kept in a gitignored folder). Read every listed file before any topic
suggestion, outline, draft, script, social copy, reply or config change, and follow
it. They outrank `positioning`: a stronger post never justifies using material the
author is not free to share. Whether or not any file is listed: no detail from the
author's job (code, designs, diagrams, metrics, incidents, project, client or
employer names), not even anonymised or "inspired by"; never ask the author for an
internal example; never read employer documents such as policies or contracts, ask
for the author's own summary instead; and flag any novel technique or code for the
author to clear before publishing, since work contracts often claim inventions. Add
`identity.disclaimer` from config as a footer on articles and newsletter issues only. X posts,
LinkedIn posts and video descriptions leave it out.

**Never invent facts for published content.** Drafts and scripts use `[NEEDS: ...]`
markers for anything only the author would know (a personal opinion, a public
source to cite, a version number). Leave the marker; do not fill it with a guess.

**Respect `positioning.honestFraming`.** When config carries a `positioning` block,
any claim about the author's experience uses `honestFraming.useThis` wording, and
nothing in `honestFraming.neverClaim` gets written — not in a draft, a bio, a video
description, or a social post, and not even when it would make a stronger hook. Readers who
know the subject will test these claims; one that collapses under a follow-up
question costs more than a weaker true one gains.

**Hold the altitude.** `positioning.altitude` says what level the content must work
at. Content pitched below `positioning.targetLevel` signals the level below it. If an
approved outline has drifted into a tutorial, say so before drafting rather than
writing it well at the wrong level.

## Where to look

| For | Open |
|---|---|
| Rules every agent follows | `.claude/rules/core.md` (loaded in every session) |
| Voice, titles and first lines, images | `.claude/rules/content/` |
| Python, packages, skill and agent files | `.claude/rules/engineering/` |
| The steps for a post, article, newsletter, Short or long video | `.claude/playbooks/`: `common.md`, then the one for the piece |
| Showing a finished piece to the owner | `.claude/playbooks/hand-over.md` |
| Who does a job; how a job is done | `.claude/agents/`; `.claude/skills/<skill>/SKILL.md` |
| Every folder; what one piece contains | `docs/STRUCTURE.md` |
| Every guard, and what enforces it | `docs/TEAM_GUARDS.md` (hooks in `.claude/hooks/`, wired in `.claude/settings.json`) |
| Which model each skill and agent uses | `docs/MODELS.md` |
| Making a Short from a link, text or a screenshot | `docs/HOW_TO_MAKE_A_SHORT.md` |
| Checks, approvals, lessons, logs, trash | `scripts/`, each with `--help` or a header that explains it |
| Tests of hooks and scripts; tests of the reviewer and of skills | `tests/`; `evals/` |
| The allowed fields of a data file | `schemas/` |
| A piece in work, parked or published | `content/active/`, `content/parked/`, `content/published/<type>/`; the list of all: `content/index.md`. Gitignored |
| Lessons, targets, logs; research and templates | `content/tracking/`; `content/library/`. Gitignored |
| The owner's rule files, numbers and notes | `private/` (gitignored) |
| Brand, author and channels | `config.json` (gitignored; shape in `config.example.json`) |

## Setup

```bash
./setup.sh
```
Creates `.venv`, installs `requirements.txt`, fetches Chromium for Playwright, and
seeds `config.json` from the example. Diagram rendering additionally needs the
native cairo library (`brew install cairo`, or `apt-get install libcairo2`); setup
checks and tells you if it is missing.

## Conventions

- When a request is covered by a skill or agent, use it rather than drafting
  directly: posts through `blog-writer`; videos through `video-scriptwriter`;
  topic ideas through the scouts. The skills carry the
  review loop, the logging and the content-limit checks; writing freehand skips them.
- Commits go through `scripts/pre-commit` (install: `ln -sf ../../scripts/pre-commit
  .git/hooks/pre-commit`). It blocks private paths and personal terms. Never bypass
  it with `--no-verify` without the author's explicit go-ahead.
- Python runs from `.venv/bin/python`, and packages are never installed globally.
- Images come from templates and code, never from an AI image model.
- Never commit generated content.
- No em-dashes in any generated blog or video copy.
