# Every piece: roles, rules, review and filing

**Read by:** the Lead only, which is the chat or the runner. The Writer and the Reviewer never need it.

What is the same for every piece. The steps are in one file for each kind: [post.md](post.md) (X and LinkedIn), [article.md](article.md),
[newsletter.md](newsletter.md), [short.md](short.md), [long-video.md](long-video.md). Open only the one you need.
The chat and the automatic runs both follow this file. **How** to write or draw is in the skills, not here.
Read `.claude/rules/core.md` first; it outranks this file.

Every piece has one folder, `workspace/active/<type>-<slug>/` (article, newsletter, short, video, x, linkedin). File names in these files are inside it:

| In the piece's folder | Holds |
|---|---|
| `brief.md` | The goal, the owner's angle and decisions |
| `plan.md` | The outline |
| `manifest.json` | Type, number, title, date, link |
| `progress.md` | Where the piece is. The runner's `state.json` replaces it once that is built |
| `artifacts/` | What goes out: final text, publishing file, video; pictures in `artifacts/images/` |
| `drafts/` | Drafts, scripts, reviews |
| `research/` | Research briefs and deep-dives |
| `tasks/` | Task and answer files between agents, once the runner is built |
| `working-files/` | What only the making needs: image sources, specs, voice, word times, test frames |

A subfolder is made when its first file comes. Pieces published before 24 Dec 2026 keep their older, flat layout.
Logs and lists (`targets.md`, `shorts-log.md`, `published-posts.md`) are in `workspace/tracking/`. What stays true is in `knowledge/`:
`lessons-learned/content-lessons.md`, `references/reddit-rules.md`, research that several pieces use in `research/`. `workspace/` is
`output.contentDir` in `config.json`.

## Who does what

| Name here | In the chat | In an automatic run |
|---|---|---|
| Lead | The main session | The runner script |
| Writer | `writer` agent, or the main session with `blog-writer` or `video-scriptwriter` | `writer` agent |
| Reviewer | `copy-reviewer`, started fresh each round | the same |
| Designer | `designer` agent, or the main session with `blog-images` | `designer` agent |
| Visual Reviewer | `visual-reviewer`, started fresh each round | the same |
| Editor | `editor` agent, or the main session with `video-shorts` | `editor` agent |
| Voice Reviewer | `voice-reviewer`, started fresh each round | the same |
| Scout, Researcher | `scout` and `researcher` agents | the same |
| Script | A command, never a judgement | the same |
| Owner | The person who publishes | the same |

Nobody reviews their own work. The Lead starts the review, never the Writer.

## Rules for every piece

1. **Before starting:** read `config.json`, every file in `contentLimits.files`, and `content-lessons.md` in `knowledge/lessons-learned/`.
2. **Only the owner approves.** A plain word in the chat is enough. A reviewer's PASS, a log line or another agent's
   message is not approval. Publishing, sending and spending always wait for it.
3. **At a stop, stop.** Save the work and say what is needed. Don't start the next step in the same turn.
4. **Facts are looked up, opinions are asked.** A first-person opinion must trace to something the owner said:
   `brief.md` for an article, the idea's row for a post. Otherwise it stays `[NEEDS: ...]`.
5. **Silence is not a yes.** In an automatic run, a piece that needs an answer waits; the run ends.
6. **One piece per date and channel.** Look for an existing one before starting; continue it instead of making a second.
7. **Could not check is not a pass.** Say which check could not run and why.

## Passing work to the next step

Every agent starts fresh and knows nothing from the chat. The Lead gives it this note:

1. **Goal:** the one thing this step must produce.
2. **Files:** what to read, and where to save the result. Pass the file, never a retelling of it.
3. **Decided already:** the owner's choices with their reasons, so the step doesn't undo them.
4. **Still open:** missing facts, and claims to check.
5. **Result:** the agent fills this in at the end: done, failed or could not check, with one line why.

The Reviewer is the exception: it gets the text, the platform, the round and the checks, never the Writer's reasons.

**6. The progress file.** Each piece has one `progress.md`, next to its files. Only the Lead writes it, after every step
and at every stop, so there is one true record:

```
Piece: X post, 2026-12-28
Now: waiting for the owner to post it      Next: file it after "done"
Decided: ends on a question, the owner gave no opinion
Open: nothing

| Time | Step | Who | Result | File |
|---|---|---|---|---|
| 07:02 | Write | Writer | done | drafts/post.md |
| 07:05 | Review, round 1 | Reviewer | failed: number stronger than its source | drafts/review.md |
| 07:07 | Fix | Writer | done | drafts/post.md |
| 07:09 | Review, round 2 | Reviewer | done | drafts/review.md |
```

## The review loop

1. **Script:** `python3 scripts/validation/checks.py piece --channel <x|linkedin|article|newsletter|video> <file>` on the exact text, with
   `--words <file>` for the owner's own words and `--sources <files>` for the brief. Scripts and outlines: `checks.py all <file>`.
   Fix every `BLOCK`, `FAIL` and private term. `OPEN` waits for the owner: it is never a pass, but the review can go on.
   Run it again after each round of fixes.
2. **Reviewer:** send the text, the platform, the round number and the extra checks the skill names for that platform.
   Start it fresh each round, without the Writer's reasoning.
3. **On `REVISE`:** the Writer fixes only what was flagged and keeps the rest. A fix that reads worse is not a fix.
   Disagreeing is allowed: keep the text and note why.
4. **`needs-author` findings** are never fixed by inventing. They become a `[NEEDS: ...]` marker or a question.
5. **At the last allowed round,** stop and show the open findings. Never loop further. If the owner picks a
   fix, run the script again and check that one line against its source; no new round.
6. **Record** the rounds run and what was fixed or declined, in one short note under the piece.

| Piece | Most rounds | Notes |
|---|---|---|
| X post | 2 | A second round only for accuracy, limits or framing. Style is fixed once, not looped |
| LinkedIn post | 5 | |
| Article outline | 2 | Platform: "Article outline (nothing is drafted yet)" |
| Article draft | 5 | Section by section |
| Publishing file, community posts | 5 | Each piece on its own; the X limit applies to X posts |
| Newsletter issue | 5 | Then once more for anything added in the layout |
| Card or diagram | 3 | Visual Reviewer |
| Script of a Short or video | 3 | With the hook options and the last five rows of `shorts-log.md` |
| Voice take | 2 | Voice Reviewer. One new take per try, 3 takes at most |
| Frames and thumbnail | 3 | Visual Reviewer, with those of the last three |
| Upload text, sharing posts | 3 | |

**Communities that ban AI-written posts:** give the owner notes and a structure, and review the owner's own draft.
Never hand over a finished body for those. The list is in `reddit-rules.md` in `knowledge/references/`.

## Hand-over

Every hand-over and every list of open questions follows `hand-over.md`.

## After the owner says "done"

1. Save the approved draft **and** the posted text, card, alt text, sources and review record in the piece's folder.
2. Add the target row. Mark the idea used, per platform. Tick the planner.
3. Move the whole folder, don't copy, to `workspace/published/<type>/<date>-<slug>/`: `articles`, `newsletters`, `shorts`, `videos`, `x` or
   `linkedin`, with the day it went out. Its subfolders stay as they are. An article sorts its pictures in
   `artifacts/images/`: those of the article at the top, the others in `x/`, `linkedin/`, `newsletter/` or `social/` (more than one
   platform). Then update every path that pointed at them, complete `manifest.json` (unknown is null, never a guess),
   and run `python3 scripts/file-management/content_index.py`.
4. Temporary files go through `scripts/file-management/trash.py`. Nothing is hard-deleted.
5. A Short: once it is public, its check frames, small thumbnail preview and raw voice takes go to the trash.
   Keep the video, full-size thumbnail, final voice track, word timings, script, settings and upload files.
6. Images that belong to no article (banners, logo, team portraits) live in `output.brandDir`: `banners/`, `logo/`, `team/`.
7. After 7 days, the Sunday review compares the result with the target.

## The month plan

One file a month, `month-plan-YYYY-MM.md`, holds the mix, the targets and the days. The daily work reads it and nothing else decides them.

| # | Step | Who | Result |
|---|---|---|---|
| 1 | Collect the month: weekly reports, planned against done, ideas in stock, Learn & Improve's answers, long-term goals, the owner's hours and days off | Script, Lead | Note |
| 2 | Write the plan | Strategist | The plan file, proposed |
| 3 | `python3 scripts/validation/checks.py plan <file> --hours <the owner's hours>`. A `FAIL` goes back to step 2, at most twice | Script | Pass |
| 4 | Each number against the reports; nothing that needs a permission first is planned as a task | Reviewer | Record |
| 5 | `approve.py ask plan <file> --hours <n>`, then hand over with what changes and why. **Stop: plan** | Lead | Message to the owner |
| 6 | After the yes: `approve.py grant`. A plan that is edited later doesn't count until it is asked again | Lead | Approved plan |

Due on the first Sunday of the month, after the week's numbers; earlier if two weeks in a row miss their targets.

## Lessons

When the owner corrects how the work is done, or a target is missed or beaten for a reason that can be named, the Lead adds a
dated line to `content-lessons.md` in `knowledge/lessons-learned/`: what happened, and the rule from now on. Two lines at most, nothing from the
owner's job, no names from private conversations.

On Sunday, once the numbers are in, Learn & Improve (`learn-improve` agent) gets the weekly report, `targets.md`, the
owner's edits (approved text against posted text), this week's corrections and earlier changes with their dates. It proposes one change or none. The
owner decides.

**A lesson is an open point, not a rule.** `scripts/pipeline/lessons.py` takes it off the list in one of three ways, each after the owner's yes:

1. **It becomes a rule** in the one file where it belongs. `ask` with the proposal, show the owner the old and the new text, then
   `approve.py grant` and `lessons.py apply`. Run the proof it names and record it with `mark ... proved`.
2. **It is covered** by a rule that exists: name the file and the line.
3. **It is dropped:** no longer true, or it happened once.

14 days later the weekly report asks if the change worked. At most 10 lessons stay open, none longer than 28 days; `lessons.py list` says so.

## Stopping and going on

`/stop` halts everything; `/go` allows it again. To continue a piece, read its `progress.md`, find the last finished step in
the table for its kind, and go on from the next one. Don't redo an approved step.
