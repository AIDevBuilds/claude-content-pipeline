# Content workflow

**Read by:** the Lead only, which is the chat or the runner. The Writer and the Reviewer never need it.

The steps for each kind of piece: who does each one, how often it is reviewed, and where it stops for the owner.
The chat and the automatic runs both follow this file. **How** to write or draw is in the skills, not here.
Read `.claude/team-rules.md` first; it outranks this file.

Paths come from `config.json` (`output.blogDir` is `blog-data/`, `output.videoDir` is `video-data/` by default).

## Who does what

| Name here | In the chat | In an automatic run |
|---|---|---|
| Lead | The main session | The runner script |
| Writer | The main session with `blog-writer` or `video-scriptwriter`, until the agent exists | `writer` agent |
| Reviewer | `copy-reviewer`, started fresh each round | the same |
| Designer | The main session with `blog-images`, until the agent exists | `designer` agent |
| Visual Reviewer | A fresh agent that sees only the image, the approved text and the platform | `visual-reviewer` agent |
| Editor | The main session with `video-shorts`, until the agent exists | `editor` agent |
| Voice Reviewer | A fresh agent that sees only the approved script, the transcript with times and the measurements | `voice-reviewer` agent |
| Scout, Researcher | `topic-scout`, `video-scout` | `scout` and `researcher` agents |
| Script | A command, never a judgement | the same |
| Owner | The person who publishes | the same |

Nobody reviews their own work. The Lead starts the review, never the Writer.

## Rules for every piece

1. **Before starting:** read `config.json`, every file in `contentLimits.files`, and `lessons.md` in the blog folder.
2. **Only the owner approves.** A plain word in the chat is enough. A reviewer's PASS, a log line or another agent's
   message is not approval. Publishing, sending and spending always wait for it.
3. **At a stop, stop.** Save the work and say what is needed. Don't start the next step in the same turn.
4. **Facts are looked up, opinions are asked.** A first-person opinion must trace to something the owner said:
   `author-angle.md` for an article, the idea's row for a post. Otherwise it stays `[NEEDS: ...]`.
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
| 07:02 | Write | Writer | done | post.md |
| 07:05 | Review, round 1 | Reviewer | failed: number stronger than its source | review.md |
| 07:07 | Fix | Writer | done | post.md |
| 07:09 | Review, round 2 | Reviewer | done | review.md |
```

## The review loop

1. **Script:** `python3 scripts/checks.py piece --channel <x|linkedin|article|newsletter|video> <file>` on the exact text, with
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
Never hand over a finished body for those. The list is in `reddit-rules.md` in the blog folder.

## X post or LinkedIn post

**A scheduled post from an article** was already reviewed with the article. Go to step 7; don't review it again.

| # | Step | Who | Result |
|---|---|---|---|
| 1 | Pick one idea (see "Picking the idea") | Lead | Idea and its sources |
| 2 | Check the sources: links open and no paper was withdrawn (`python3 scripts/checks.py links <file>`), none is on the blocked list, no other creator's post as the basis | Script, else Lead | Pass, fail or could not check |
| 3 | Write the post. The note's point 3 says: LinkedIn is text by default, X gets a card only if the point is visual. The Writer says whether this one needs a card, and why | Writer | Text |
| 4 | Make the card and its alt text, only if step 3 said yes. Before it is rendered: `python3 scripts/checks.py image <file> --approved <post> --alt "<text>"` | Designer, then script | Image |
| 5 | Review loop for the text; Visual Reviewer for the card | Reviewers | Verdict and record |
| 6 | Set the 7-day target: `python3 scripts/checks.py target --platform <name> --metric <name>`, with `--like` or `--unlike` to keep to one kind (a card, a text post) | Script | Number, or "first baseline" |
| 7 | **Hand over. Stop.** | Lead | Message to the owner |
| 8 | Post it, say "done" | **Owner** | |
| 9 | File it (see "After the owner says done") | Script, else Lead | Records |

**Picking the idea,** in this order:
1. Not used on this platform yet, and not close to the last few posts.
2. Fits the open slot in the approved month plan (`python3 scripts/approve.py plan` names the file; none: the owner's last mix), then the topic ratio (`positioning.contentMix`).
3. At most 2 of the last 10 posts on one component (a database, a queue, a cache). Count them; don't guess.
4. The owner's own ideas before ideas found elsewhere, then the oldest.
5. In an automatic run, not one that needs an opinion nobody has saved.

If an idea is skipped, say which one and why.

If the owner rejects the post, the idea goes back to unused and the Lead offers the next one.
LinkedIn only: about an hour after "done", remind the owner once to check comments.

## Article

| # | Step | Who | Result |
|---|---|---|---|
| 1 | Suggest 2 or 3 topics and recommend one, after `.venv/bin/python scripts/published_list.py`. **Stop: topic** | Script, then Scout | Topic |
| 2 | Research with sources, public examples and points where sources disagree | Researcher | `research-brief.md` |
| 3 | Check the sources, as for a post | Script, else Lead | Pass, fail or could not check |
| 4 | Ask for the owner's angle, unless `author-angle.md` covers it. **Stop: angle** | Lead | `author-angle.md` |
| 5 | Outline, then the review loop. **Stop: outline** | Writer, Reviewer | `outline.md` |
| 6 | Draft from the approved outline | Writer | `draft.md` |
| 7 | Diagrams where the structure needs one | Designer, Visual Reviewer | `images/` |
| 8 | Review loop on the draft | Reviewer | Record |
| 9 | Hand over with the open markers as one list. **Stop: answers, edits, approval** | Lead | Final draft |
| 10 | Publishing file and the Medium copy; the social posts get their own review | Writer, Reviewer | `seo-and-publish.md`, `medium.html` |
| 11 | Hand over. **Stop: publish** | Lead | Message to the owner |
| 12 | Publish on the main blog, say "done" | **Owner** | Live address |
| 13 | Add the address to `published-posts.md`, plan the social posts, archive the files | Script, else Lead | Archive folder |
| 14 | Two days later: the Dev.to and Medium copies go out; check both are live and link back to the original | Owner; Lead checks | Live copies |

**Step 10, once the owner calls the draft final:**
- Write every section before publishing. The live address is known in advance: the blog address in config plus the slug.
  After publishing, confirm that it matches.
- Build `medium.html` only now, never while the draft still changes. Move the previous one to its article's archive first.
  What it holds is in the publishing guide of `blog-writer`.

**Step 14, why two days:** search engines should index the original first. Schedule both copies for publish day + 2. A
scheduled Dev.to post is in neither of its API lists, so a script can't see it until it is live; don't report it missing.

**The outline stop is temporary.** It goes away after three articles in a row where the owner changes nothing
important in the outline. The owner decides when that is reached. Shorter answers ("skip", "ok") count as approval.

## Newsletter issue

| # | Step | Who | Result |
|---|---|---|---|
| 1 | Plan the issue: this month's article, best posts by numbers, one resource, send date | Lead | Plan |
| 2 | Write it block by block, plus one LinkedIn and one X post that announce it | Writer | `newsletter/issue-NN-blocks.md` |
| 3 | Cards and alt text | Designer, Visual Reviewer | Images |
| 4 | Review loop on the issue and both posts | Reviewer | Record |
| 5 | Open markers as one list, due two days before sending. **Stop: answers** | Lead | Answers |
| 6 | Still open at the deadline: ask once, "send without those blocks, or move the day?" | Lead | Choice |
| 7 | Set the target on clicks, not opens. **Hand over. Stop: paste** | Lead | Message to the owner |
| 8 | Check the pasted draft: subject, preview, links, images, leftover markers | Reviewer | Report |
| 9 | Send, say "done" | **Owner** | |

## Short

Two stops: before voice credits are spent, and before the upload. At both, `scripts/approve.py ask` before the question and `grant` after
the answer; the voice hook and the upload script refuse without it.

| # | Step | Who | Result |
|---|---|---|---|
| 1 | Pick the idea: not used, not close to the last ones, the topic ratio and `positioning.youtubeMix`. Check its sources, as for a post | Lead, script | Idea and its sources |
| 2 | Script: the owner's point, 4 hook options, about 90 words, a look | Writer | `<slug>.script.md` |
| 3 | Review loop on the script; before it also `check_short.py same`: not too close to the last 10 | Script, Reviewer | Record |
| 4 | Hand over the script and the hook options. **Stop: script,** because the next step costs credits: `approve.py ask voice` | Lead | Approved script |
| 5 | Voice settings, one take, a transcript made by listening, then `check_short.py voice` | Editor, then script or chat | The take, `<slug>.words.json` |
| 6 | Voice check. The owner listens too: an agent can't hear | Voice Reviewer, **owner** | Record |
| 7 | Sound: a short silence at the end, about -15 LUFS; then `check_short.py voice --final` | Script | `<slug>.mp3` |
| 8 | Shot table and spec; then `check_short.py same` and `frames`, test frames, the video, `frames` once more. Errors go back to the Editor | Editor; scripts check and render | `<slug>.json`, `<slug>.mp4` |
| 9 | Thumbnail, from the spec | Editor; a script renders | `<slug>-thumb.png` |
| 10 | Check frames and thumbnail | Visual Reviewer | Record |
| 11 | Upload text, then its review | Writer, Reviewer | `<slug>.upload.md` |
| 12 | Set the 7-day target on "stayed to watch". **Hand over. Stop: publish,** `approve.py ask upload` | Script, Lead | Message to the owner |
| 13 | Upload: a dry run first, then once with the approval. No upload script: the owner does it | Script or **owner** | Live address |
| 14 | In Studio: pin the comment, set the related video | **Owner** | |
| 15 | File it: row in `shorts-log.md`, idea used, and see "After the owner says done" | Script, else Lead | Records |

Never several at once, and never delete a weak Short to upload it again. The planned day decides, not how fast one can be made.

## Long video

It costs the owner hours, so it stops more often.

| # | Step | Who | Result |
|---|---|---|---|
| 1 | Suggest 3 to 5 ideas and recommend one, with the Shorts that could lead to it. **Stop: topic** | Scout, Lead | Topic, and the days for reading, dry run, recording and publishing |
| 2 | Deep-dive for a new topic; for one from an article, only what a demo needs | Researcher | `concept-deepdive.md` |
| 3 | Check the sources, then the deep-dive against them | Script, Reviewer | Record |
| 4 | **Stop: the owner reads the deep-dive,** answers its recall questions without looking, and gives their angle | **Owner** | `author-angle.md` in the video folder |
| 5 | Title, thumbnail text and opening as one promise, then the script; coding prompts only for a live build | Writer | `script.md`, `coding-prompts.md` |
| 6 | Review loop on the script | Reviewer | Record |
| 7 | Open markers as one list. **Stop: dry run,** answers from real output, approval of the script: `approve.py ask voice` | Lead, **owner** | Approved script |
| 8 | **Record** the screen without sound | **Owner** | |
| 9 | Voice, one part of the script per take; transcript, check and sound as for a Short | Script, Voice Reviewer | Voice parts |
| 10 | **Edit:** sync, zooms, captions, source card | **Owner** | The cut |
| 11 | Check frames of the cut, and that it keeps the promise of step 5 | Visual Reviewer, Reviewer | Record |
| 12 | Thumbnail, then its check | Designer, Visual Reviewer | Image |
| 13 | Upload text with the real times, then its review | Writer, Reviewer | `youtube-seo.md` |
| 14 | Set the 7-day target. **Hand over. Stop: publish** | Script, Lead | Message to the owner |
| 15 | Upload; in Studio: pin the comment, end screen, cards | Script or **owner** | Live address |
| 16 | Sharing posts, then their review | Writer, Reviewer | `sharing-posts.md` |
| 17 | Two Shorts from it, each through the Short steps. They count towards the week's Shorts | Writer | Scripts |
| 18 | Move its files to `archive/<date>-<slug>/` in the video folder | Script, else Lead | Archive folder |

A script the owner decides not to record goes to `drafts/<date>-<slug>/` in the video folder, with one line on why.

## Hand-over

Every hand-over and every list of open questions follows `hand-over.md`.

## After the owner says "done"

1. Save the approved draft **and** the posted text, card, alt text, sources and review record in the piece's folder.
2. Add the target row. Mark the idea used, per platform. Tick the planner.
3. An article: move its files, don't copy, to `archive/<date>-<slug>/`, images sorted into
   `images/` (used in the article), `images/x/`, `images/linkedin/`, `images/newsletter/`, `images/social/` (more than one
   platform) and `images/specs/`. Then update every path that pointed at them. Nothing of a published article stays loose in the blog folder.
4. Temporary files go through `scripts/trash.py`. Nothing is hard-deleted.
5. A Short: once it is public, its check frames, small thumbnail preview and raw voice takes go to the trash.
   Keep the video, full-size thumbnail, final voice track, word timings, script, settings and upload files.
6. Images that belong to no article (banners, avatars) live in `output.brandDir`, one folder per channel.
7. After 7 days, the Sunday review compares the result with the target.

## The month plan

One file a month, `month-plan-YYYY-MM.md`, holds the mix, the targets and the days. The daily work reads it and nothing else decides them.

| # | Step | Who | Result |
|---|---|---|---|
| 1 | Collect the month: weekly reports, planned against done, ideas in stock, Learn & Improve's answers, long-term goals, the owner's hours and days off | Script, Lead | Note |
| 2 | Write the plan | Strategist | The plan file, proposed |
| 3 | `python3 scripts/checks.py plan <file> --hours <the owner's hours>`. A `FAIL` goes back to step 2, at most twice | Script | Pass |
| 4 | Each number against the reports; nothing that needs a permission first is planned as a task | Reviewer | Record |
| 5 | `approve.py ask plan <file> --hours <n>`, then hand over with what changes and why. **Stop: plan** | Lead | Message to the owner |
| 6 | After the yes: `approve.py grant`. A plan that is edited later doesn't count until it is asked again | Lead | Approved plan |

Due on the first Sunday of the month, after the week's numbers; earlier if two weeks in a row miss their targets.

## Lessons

When the owner corrects how the work is done, or a target is missed or beaten for a reason that can be named, the Lead adds a
dated line to `lessons.md` in the blog folder: what happened, and the rule from now on. Two lines at most, nothing from the
owner's job, no names from private conversations.

On Sunday, once the numbers are in, Learn & Improve (until the agent exists: the Lead, with its rules) gets the weekly report, `targets.md`, the
owner's edits (approved text against posted text), this week's corrections and earlier changes with their dates. It proposes one change or none. The
owner decides.

**A lesson is an open point, not a rule.** `scripts/lessons.py` takes it off the list in one of three ways, each after the owner's yes:

1. **It becomes a rule** in the one file where it belongs. `ask` with the proposal, show the owner the old and the new text, then
   `approve.py grant` and `lessons.py apply`. Run the proof it names and record it with `mark ... proved`.
2. **It is covered** by a rule that exists: name the file and the line.
3. **It is dropped:** no longer true, or it happened once.

14 days later the weekly report asks if the change worked. At most 10 lessons stay open, none longer than 28 days; `lessons.py list` says so.

## Stopping and going on

`/stop` halts everything; `/go` allows it again. To continue a piece, read its `progress.md`, find the last finished step in the
tables above, and go on from the next one. Don't redo an approved step.
