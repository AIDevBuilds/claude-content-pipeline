# Changelog

Notable changes to the pipeline: agents, skills, hooks, templates and docs.
Generated content (`workspace/`) is gitignored and not tracked here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- **`knowledge/` holds only what stays true:** `decisions/`, `lessons-learned/`, `preferences/`, `project-context/`, `references/`, `research/`. Plans moved to `workspace/planning/`; lessons are in `knowledge/lessons-learned/content-lessons.md`. After updating, move your own files and point `contentLimits.files` and `brand` in `config.json` to the new paths.
- **New `workspace/` layout.** A piece keeps its files in `artifacts/`, `drafts/`, `research/`, `tasks/` and `working-files/`; `record.json` is now `manifest.json`; `library/` is `shared/`; idea lists are in `workspace/backlog/`. Published pieces in the old, flat layout still work. After updating, rename `record.json` to `manifest.json` in every piece, `library/downloads`, `research` and `templates` to `shared/assets`, `references` and `templates`.
- Removed the guides in `docs/` that repeated `workflows/` (blog, video, Short) and the model table. The Short upload checklist is now in `workflows/short.md`.
- Agents `scout`, `researcher`, `writer`, `designer`, `visual-reviewer`, `editor`, `voice-reviewer`, `learn-improve` and `strategist`. `scout` and `researcher` replace `topic-scout` and `video-scout`; `copy-reviewer`, `blog-writer` and `video-scriptwriter` are rewritten and much shorter, with one guide for each kind of piece.
- `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `SUPPORT.md` and `AUTHORS.md`, written for this repo. Before, the first three were the general ones of the account.
- `scripts/validation/schemas/` and `schema_check.py`: the allowed fields of a piece's `manifest.json`, checked by `content_index.py` and `validate.py`.
- `scripts/file-management/content_index.py`: writes `workspace/index.md`, one list of every piece, from the `manifest.json` in each folder, and names folders without one.
- `workflows/`: the steps for each kind of piece, one file each, with `common.md` for what they share and `hand-over.md` for the message to the owner.
- `.claude/rules/`: `core.md` (before: `.claude/team-rules.md`) loads in every session; `content/` (voice, openings, images) and `engineering/` load when a matching file is opened. `CLAUDE.md` is shorter and points to them.
- `scripts/pipeline/approve.py` and `.claude/hooks/approval_gate.py` (G11): spending voice credits, an upload and a month plan need the owner's yes, read from what the owner typed after the question. A changed file needs a new yes. The hook refuses voice generation without it.
- `scripts/pipeline/lessons.py` (G19, G21): a lesson becomes a rule in one file after the owner's yes, is marked as covered, or is dropped. Lists changes that are due for a check after 14 days.
- `scripts/validation/checks.py`: `piece` (length, footer, open markers, copied text), `image` (numbers on a card against the approved text), `links`, `target` (a 7-day target from past results) and `plan` (a month plan: hours add up, targets come from past results).
- `scripts/reporting/team_log.py health` (G18): silent agents, repeated fails, runs that never finished and unusual usage. A number nobody recorded is called missing, never zero.
- `scripts/reporting/published_list.py`: writes one list of what is already published.
- `video-shorts`: ten looks (`assets/looks.json`, one example each), guides for looks and the spec, and `check_short.py` (G31), which checks the take against the approved words, similarity to the last ten Shorts, and text outside its card.
- `video-thumbnail`: `--spec <file.json>` describes a thumbnail in a file instead of command options (`thumb_spec.py`).
- `scripts/publish-skills.json`: `agent-forge` and `prove-skill` are published to AIDevBuilds/skills as the `agent-kit` plugin (0.1.0), so they can be installed in any project. The empty `writing` plugin is dropped.
- `run_skill_tests.py --skills-dir`: tests skills kept outside `.claude/skills/`, for example in `plugins/<name>/skills`. `new --private` refuses to write when `private/` is not git-ignored.
- `lint_agent_files.py` with no file named also checks `plugins/*/` and top-level `agents/` and `skills/`.
- `.claude/hooks/move_pointers.py` (after every Bash command): when `mv`, `git mv` or `scripts/file-management/trash.py` moves a file, it looks for the old path in files git does not track (`private/`, `blog-data/`, `video-data/`) and in the project's memory notes, which normal searches skip, and gives Claude the lines to update. It only adds a note: nothing is blocked or edited. Silent when nothing points at the old path. Redirections (`2>&1`, `> file`), heredoc text and words that only follow `trash.py` are not read as moved files.
- `scripts/validation/checks.py voice` and `scripts/voice_rules.json`: finds dashes, words and phrases that read as generated before the reviewer sees a text, with file and line. Some block; words with a technical sense (`unlock`, `robust`) and wordy phrases (`in order to`) are only noted. Links, file names and code are skipped. `checks.py all` runs this and the content-limit scan, and is now the first step of the review loops in `blog-writer` and `video-scriptwriter`.
- `prove-skill` skill (2.11, first merged as `test-skill`): proves a skill changes behaviour. Each skill gets 2-3 scenarios (a realistic request with pressures toward the wrong move, plus checkable "Pass if" lines) and trigger cases. Each scenario runs 3 times without the skill and 3 times with it, in fresh subagents, and a fresh judge grades every reply without knowing which run it came from. A scenario meets the bar when the baseline fails at least 2 of 3 and the skill passes 3 of 3. `scripts/run_skill_tests.py` prints identical prompts, records verdicts with the skill's hash (older results show as STALE) and writes the report to `evals/skills/<skill>/results/`. The skill ships its own 7 scenarios.
- `agent-forge` skill (2.10, first merged as `write-agent-file`): the house standard for agent files, skills and `CLAUDE.md`: templates for an agent and a skill, rules for the description line, steps that each end in a checkable "Done when", a size budget (skill 150 lines, agent 120), and a list of every rule with what enforces it. Its `lint_agent_files.py` checks names, descriptions, pinned models, tools, budgets, broken links, missing "Done when" lines and em-dashes. Pre-commit holds a new agent or skill file to `--strict` and only blocks a changed one on errors; CI runs the lint and every `.claude/skills/*/scripts/test_*.py`.
- `docs/TEAM_GUARDS.md` (G23): every team guard, numbered 1 to 30, with what it does, what enforces it (tool limit, hook, code check, eval or prompt), the skills that use it, the agents that need it, its status and its test. 16 of 30 built; the prompt-only ones are the list to harden next.
- `scripts/validation/checks.py limits` (G25): scans drafts, scripts, card text and replies against the private terms list (`private/public-denylist.txt`) before review, with file and line for each hit. Case-insensitive; short terms match whole words only.
- `scripts/validation/agent_checks.py`, run by pre-commit (G13, G14): a staged agent file must name a full model ID (no `opus`/`sonnet` aliases, no `inherit`) and have an eval results file holding its exact `agent-file-sha256`. An agent without an eval set yet gets a warning. The current agents are unchanged and still use aliases: the check applies the next time each file changes.
- `.claude/hooks/log_run.py` and `scripts/reporting/team_log.py` (G17): every agent run adds a start line (agent type, task) and a finish line (agent id, a 200-character summary) to `private/team/runs.jsonl`; no transcript is read. `team_log.py` adds manual run lines (result, tokens, minutes) and decision rows to a piece's `decisions.tsv`, and shows the last runs.
- `.claude/hooks/no_delete.py` (G27) and `scripts/file-management/trash.py`: shell deletes (`rm`, `rmdir`, `unlink`, `find -delete`, Python delete one-liners) are refused unless every target is scratch (the session scratchpad, `video-data/.cache/`, `__pycache__`, `.DS_Store`, the STOP file). `scripts/file-management/trash.py` moves files to `private/trash/<date>/` instead; only the owner empties it. Applies to every session.
- `.claude/hooks/git_safety.py` (G26): subagents may only read git and GitHub (status, diff, log, show, `gh pr view` and the like); commit, push, merge, rebase, reset, checkout, tag, stash and writing `gh` commands are refused. For everyone, the main session included, it refuses skipping hooks or signing (`--no-verify`, `commit -n`, `--no-gpg-sign`, `-c commit.gpgsign=false`, `-c core.hooksPath`) and force-pushing or deleting `main`/`master`.
- `.claude/hooks/owner_map.py` (G10, one writer per file): refuses a subagent's write to a record file another agent owns, using `private/team/owners.json` (shape in `.claude/hooks/owners.example.json`). Covers the file tools and shell writes. No map, no opinion; the main session is not limited. Shared helpers in `hooklib.py`. CI and `setup-github.sh` now run every `.claude/hooks/test_*.py`.
- `.claude/team-rules.md` (now `.claude/rules/core.md`): one shared rules file every agent reads first (stop switch, hard rules, approval gates, one job and one writer per file, readers can't act, git and delete safety, hand-over format), with each rule's enforcer named. Owner-specific additions go in `private/team/rules-local.md`.
- `.claude/hooks/stop_switch.py` (PreToolUse, every tool): while `private/team/STOP` exists, subagents are refused every tool call and the main session may only read and remove the file. `/stop` and `/go` commands create and remove it. Tests in `test_stop_switch.py`, run by CI and `setup-github.sh`.
- `.claude-plugin/plugin.json`: the repo can be listed in a plugin marketplace as `content-pipeline` (skills and agents from `.claude/`). It still needs a clone, `./setup.sh` and your own `config.json`.
- `scripts/publish-skills.py` and `scripts/publish-skills.json`: one-way copy of shared skills to the plugin marketplace repo. Stamps each `SKILL.md` with its source, writes a hash manifest, and opens a pull request there. Dry run by default; `--check` lets the marketplace's CI reject hand-edits to the copies.
- `.claude/hooks/guard_plugin_cache.py` (PreToolUse): refuses edits to installed plugin copies under `~/.claude/plugins/`, which are lost on the next update, and points to the source repo. Tests in `test_guard_plugin_cache.py`, run by CI and `setup-github.sh`.

### Changed
- **New folder structure.** `content/` is now `workspace/`. `.claude/playbooks/` is now `workflows/`. The scripts are grouped: `scripts/validation/` (with `schemas/`), `file-management/`, `reporting/` and `pipeline/`; `scripts/pre-commit` stays where it was, so its git link keeps working.
- **`private/` is gone.** Your rule files, the owner map and `STOP` are read from `config/`, approvals and the run log from `logs/`, removed files go to `trash/`, private test cases to `evals/local/`. `knowledge/` and `observability/` are for your own notes and numbers. Git ignores all of them, and `pre-commit` refuses them.
- **After updating, move your own files:** `content/` to `workspace/`; `private/public-denylist.txt`, `private/local-only-paths.txt`, `private/team/owners.json` and `rules-local.md` to `config/`; `private/team/approvals/` and `runs.jsonl` to `logs/`; `private/trash/` to `trash/`; `private/evals/` to `evals/local/`. In `config.json`, set `output.contentDir` to `workspace` and correct the paths in `contentLimits.files`.
- The tests of hooks and scripts moved from `.claude/hooks/` to `tests/hooks/` and `tests/scripts/`. Skills keep their own tests, so a copied skill stays complete.
- **One folder (`workspace/`) replaces `blog-data/` and `video-data/`.** Each piece has one folder: `workspace/active/<type>-<slug>/` while in work, `workspace/published/<type>/<date>-<slug>/` once it is out, `workspace/parked/` if it isn't used. Logs are in `workspace/tracking/`, research and templates in `workspace/library/`. **If you use this repo:** move your own files (`blog-data/draft.md`, `outline.md` and `images/` into one `workspace/active/article-<slug>/`, `archive/` into `workspace/published/articles/`, `lessons.md`, `targets.md` and the logs into `workspace/tracking/`) and replace `output.blogDir` and `output.videoDir` in `config.json` with `"contentDir": "workspace"`. The old folders stay ignored by git.
- A Short's number is in its `record.json`, no longer in the folder name. `video-thumbnail` writes the image next to its `--spec` file, or to `--output`.
- `blog-images`, `video-shorts` and `video-thumbnail`: rewritten to be shorter, with a "Done when" for each step, and pinned to `claude-sonnet-5-6`. `topic-scout` and `video-scout` use the same pin.
- The disclaimer goes on articles and newsletter issues only, not on X posts, LinkedIn posts or video descriptions.
- Hooks also recognise an agent that was started by itself (`claude -p --agent`), so the stop switch and the file owners apply to it. Helpers of Claude Code itself are no longer logged as agent runs.
- `blog-writer`: before an article's outline, asks one short round of questions about the author's own view, never about their job, and saves the answers in `author-angle.md`. First-person opinions in the outline and draft must trace to an answer. The outline now goes through `copy-reviewer` (at most 2 rounds) before you see it.
- `video-scriptwriter`: a full video reuses the article's `author-angle.md`, or asks the same questions when there is none.
- `copy-reviewer`: takes its word list from `scripts/voice_rules.json`. Words with a technical sense are blocking only as filler, and wordy phrases no longer count as a sign of generated text. Pinned to `claude-opus-5-6`. Three public eval cases added (05 to 07).

### Removed
- `scripts/setup-github.sh`, the one-time helper that created the GitHub repo. It renamed the current branch to `main` and pushed to it, so running it again was not safe.

## [0.3.1] - 2026-11-30

### Added
- `video-scriptwriter`: once a long video is published, its files move to `video-data/archive/<date>-<slug>/`; a script that won't be recorded goes to `video-data/drafts/`. Mirrors the `blog-writer` archive rule.
- `config.example.json`: optional `output.trackerFile`, `output.brandDir` and `output.inboxDir`. Skills read the weekly tracker, brand folder and screenshot inbox from config instead of fixed paths, and skip any that is not set.

### Changed
- `blog-writer`, `blog-images`, `video-scriptwriter` and `docs/HOW_TO_MAKE_A_SHORT.md` no longer name fixed locations for the tracker, brand images or the inbox.
- `blog-images`, `video-shorts` and `video-thumbnail` state the output-folder convention once (defaults `blog-data/` and `video-data/`, overridden by `output.blogDir` / `output.videoDir`); `topic-scout` and `blog-writer` treat `published-posts.md` and the newsletter template as optional.
- `video-thumbnail/scripts/generate_thumbnail.py` renamed to `render_thumbnail.py`, matching the other renderers.
- Skill and reference docs no longer carry dated "added on" notes; history lives in this changelog.
- README: a "Contributing and releases" section (community files, changelog, tags, `scripts/setup-github.sh`).

### Removed
- The root `analytics/` entries in `.gitignore`, `scripts/pre-commit` and `scripts/validate.py` (local tooling now lives under the gitignored `private/`).
- `openpyxl` from `requirements.txt` (no public code uses it).
- Three author-specific rows from `docs/MODELS.md`.

## [0.3.0] - 2026-11-30

### Added
- `blog-images` flow diagrams (`scripts/render_flow.py`, `references/flow.md`, `assets/flow/template.html`, `examples/flow-example.json`): a process with ordered steps, gates and loops, rendered as an interactive HTML page and a PNG, or with a motion style (`glow`) as a looping GIF or MP4 for an occasional animated post.
- `blog-images` card layouts: `"theme": "paper"` (tinted canvas, serif title, brand mark top right; the default for social cards), `"layout": "split"` (two options side by side, with tick and cross markers per line) and `"size": "cover"` (1600x840 article banner with an optional row of icon tiles).
- `video-shorts` custom thumbnail (`scripts/render_thumbnail.py`, `assets/thumbnail.html`).
- Lucide icons (ISC licence) for the new cards, flows and Shorts, with their approved uses in `icon-map.json`.
- `config.example.json`: `brand.diagram.paper`, `accentSuccess` and `accentDanger` in the light palette, and `brand.mark` / `brand.markDark` (path to your logo for the paper theme).
- `video-scout`: an optional demand check with the vidIQ MCP tools (read-only, at most 4 calls per run), used only when the tools are available.
- `blog-writer` and `video-scriptwriter`: a lessons log read before writing, a 7-day target on every piece handed over, and an archive-and-clean-up rule once an article is published.

### Changed
- `copy-reviewer` (v4): AI-writing patterns from Humanizer (MIT) added to the generated-text check, counted toward the existing "more than one formula" rule; chatbot residue blocks on its own; a caller's extra checks are strictly pass or fail. Passed the eval set with zero false PASS.
- `render_cardgrid.py`: text is measured from the installed fonts (with a deliberately wide fallback), so titles and tags no longer overrun; a footer starting with "Source" renders as small fine print.
- Secrets guard and permission rules also cover OAuth client-secret files and the local YouTube stats folder.
- `.gitignore`, `scripts/pre-commit` and `scripts/validate.py` treat `analytics/` (local dashboards and saved stats) as private.
- `docs/HOW_TO_MAKE_A_SHORT.md` and the `video-shorts` skill follow the new thumbnail and spec.

## [0.2.0] - 2026-11-14

### Added
- `copy-reviewer` agent: an independent reviewer that reads a post, article or script cold and returns PASS or a numbered list of fixes. Used in a write-review loop (fresh agent per round, at most 5 rounds) by `blog-writer` and `video-scriptwriter`. A calling skill can send extra checks.
- `video-shorts` skill: renders a branded vertical Short (1080x1920 MP4) from a voiceover and a small JSON spec with a fixed Remotion template and word-by-word captions.
- `blog-images` card-grid template (`render_cardgrid.py`, `references/cardgrid.md`): portrait and landscape infographics for 4 to 8 parallel items, with Lucide line icons (`assets/icons/`, ISC licence) picked by `pick_icon.py`.
- `docs/HOW_TO_MAKE_A_SHORT.md` and `docs/MODELS.md` (which model each skill and agent uses).
- `identity.disclaimer` in `config.example.json`: an optional footer added to every post and video description.
- `brand.diagram.light.accentB` in `config.example.json` (second accent for the light palette).
- `openpyxl` in `requirements.txt` for reading analytics exports.
- `CHANGELOG.md`.
- `contentLimits.files` in `config.example.json`: a list of the author's own rule files (kept in a gitignored folder). Every skill and agent reads them before writing; without them a generic baseline still applies.
- `scripts/pre-commit`: refuses a commit that stages a private path or a personal term (values from `config.json`, plus `private/public-denylist.txt`), or whose author email contains one, and runs `scripts/validate.py`. Extra local-only paths go in `private/local-only-paths.txt`.
- `evals/copy-reviewer/`: an eval set for the `copy-reviewer` judge (four generic example cases, the case format, how to run it, and the pass bar: zero false PASS), rerun whenever the reviewer's prompt, model or calling review loops change.
- `video.voice` in `config.example.json`: the ElevenLabs voice and model for Shorts.
- `video-shorts/examples/example.json`: a generic worked example spec.

### Changed
- `copy-reviewer`: explicit verdict rule. REVISE only for a blocking finding (accuracy, framing, limits, clear generated tells, a failed caller check, platform limits, or text the reader cannot follow); taste goes in optional notes after a PASS. Calibrated against the eval set after the baseline flagged too much already-approved copy.
- `scripts/validate.py` checks every public file (tracked or addable), not only `.claude/**/*.md`, with generic patterns only: no private paths, no real channel URLs, no home-folder paths, no personal email addresses, placeholders only in `config.example.json`, no runtime output inside skills, and (locally) none of your `config.json` values. The hardcoded brand pattern is gone.
- Skill folders follow one layout: `SKILL.md`, `scripts/` (code), `references/`, `assets/` (fonts, icons, templates), `examples/`. Moved `blog-images` scripts to `scripts/`; `video-thumbnail` script to `scripts/`, template and fonts to `assets/`, sample to `examples/`; `video-shorts` renderer to `scripts/`, fonts and icons from `public/` to `assets/`.
- `video-shorts` no longer writes inside the skill: the voiceover copy, fonts and props go to `<output.videoDir>/.cache/shorts/` and Remotion reads them via `--public-dir`. `.gitignore` covers `**/.cache/`.
- `video-shorts` template: anything timed at 0 (header, nodes, chips, notes, meters) is fully drawn on frame 0, so the hook frame is never blank. New spec options: `dividers` (dashed vertical boundary lines), edge styles as an optional third element of an edge (`tone`, `glow`, `width`), and chip `between` (centred between two nodes, follows them) and `toneAt` (turns to the problem colour).
- `video-shorts` template: the top band no longer carries text, because YouTube's controls cover it on Android and iOS. The series label moved to y 262, above the header, and the header moved down 12px. Safe-zone notes updated in `SKILL.md`.
- `blog-images` card grid: concept-explainer cards put the public source in the footer instead of a takeaway.
- `blog-writer` and `blog-images`: a published article's files and images are archived together in `blog-data/archive/<date>-<slug>/`, with social images sorted into `images/x/`, `images/linkedin/`, `images/newsletter/` (or `images/social/`) and specs in `images/specs/`; `blog-data/images/` holds only the article in progress; brand images live in `blog-data/channel-updates/`.
- Moved the workflow guides (`WORKFLOW.md`, `VIDEO_WORKFLOW.md`, `HOW_TO_MAKE_A_SHORT.md`, `MODELS.md`) into `docs/`. `README.md`, `CLAUDE.md` and `CHANGELOG.md` stay at the root.
- `blog-images` now uses the light palette by default; the dark palette is used only on request.
- `render_svg.sh` passes cairo the first named font family instead of a CSS fallback list, so bold and italic render correctly.
- `blog-writer`: review loop on the draft and on every piece of social copy, a ~3,000-word length budget with a suggested split, a two-week X drip package, LinkedIn follow-up posts, a Medium AI-disclosure note, a newsletter CTA and disclaimer footer, newsletter issues written in the template's block format, and a content-limit check before handing over a draft.
- `video-scriptwriter`: content limits section and an independent review of every script.
- `topic-scout` and `video-scout`: `model: opus`; `provenStrengths` used only to judge credibility, never as material; examples from public sources.
- `guard_secrets.py`: docstring now states exactly what the hook does and does not catch (interpreters that open a secret file are blocked; commands that never name the file are not), and points to the sandbox for OS-level enforcement.
- `CLAUDE.md`: hard rules for content limits, honest framing, altitude, `[NEEDS: ...]` markers; skill and agent conventions.
- `.gitignore`: `private/` (author notes that must never be committed).
- `blog-writer`: a "Hooks and packaging" rubric for titles, openings, X launch and drip posts, LinkedIn launch and follow-ups, and newsletter subjects (3 to 4 options in different patterns, 7 pass/fail rules, one promise across the package, LinkedIn first line under about 140 characters, a hook record in `seo-and-publish.md`), from an independent audit.
- `video-scriptwriter` and `video-shorts`: hook rules (4 options in different patterns, frame 0 and first line agree, no warm-up, a payoff the video delivers, altitude and honest framing), packaging for full videos (title, thumbnail and cold open as one promise, re-hooks), series-shaped script structure instead of one fixed format, an originality check against the last five Shorts for YouTube's inauthentic-content rule, related video and pinned comment for every Short, and a `video-data/shorts-log.md` performance log.
- `positioning.contentMix` in `config.example.json` (optional ratio between two content tracks, e.g. 2 architecture : 1 AI); `topic-scout` proposes from the under-served track and `blog-writer` interleaves drips to keep the feed near it.

## [0.1.0] - 2026-08-22

### Added
- Initial pipeline: `topic-scout` and `video-scout` agents; `blog-writer`, `blog-images`, `video-scriptwriter` and `video-thumbnail` skills; the `guard_secrets.py` PreToolUse hook and its tests; `config.example.json`; `setup.sh`; CI workflow.
