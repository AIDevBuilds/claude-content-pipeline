---
name: video-shorts
description: Use when a Short's script is approved and its voiceover exists, or for "render the Short for this article". Renders a branded vertical video (1080x1920 MP4) and its thumbnail from a small JSON file, never with an AI video model. Not for the script; that is video-scriptwriter.
model: claude-sonnet-5-6
---

# Render a Short

A channel's Shorts have to look like one set, and still each be its own video: YouTube refuses to pay for channels whose videos
look interchangeable. So the template is fixed (`src/Short.tsx`), and what goes into it changes every time. Colours, brand name and
address come from `config.json`; never edit the template to change a brand.

Paths below use `workspace/`, the default. If `output.contentDir` in config names another folder, use that.

## Read first

1. [core.md](../../rules/core.md): limits, honest claims, the owner's approvals.
2. `config.json`: `identity`, `brand`, `video`, `positioning`, `output`. Then every file in `contentLimits.files`.
3. The approved script, and the specs and thumbnails of the last three Shorts in `workspace/published/shorts/`.

**Once per machine:** `cd .claude/skills/video-shorts && npm install` (never `npm -g`), Chromium from `./setup.sh`, and `ffprobe`.

## Steps

### 1. Check what you have
Each Short in work has a folder, `workspace/active/short-<slug>/`, with its number in `manifest.json`, and its files start with `<slug>`: the
script in `drafts/`; the spec, sound, word times and test frames in `working-files/`; the video, thumbnail and upload text in `artifacts/`. The words come from
the approved script or from a published post, word for word. Never write a claim here.
```bash
C=.claude/skills/video-shorts/scripts/check_short.py
.venv/bin/python $C same drafts/<slug>.script.md      # too close to one of the last 10, or over 110 words
```
```bash
python3 scripts/pipeline/approve.py ask voice drafts/<slug>.script.md    # then ask the owner in the chat and end the turn
python3 scripts/pipeline/approve.py grant short-<slug>-voice       # after the answer; it finds the yes itself
```
Done when: both pass. The next step costs credits, and a hook refuses it without this approval.

### 2. Voiceover and word timings
Only in the chat. Voice and model: `video.voice` in config; if it isn't set, ask the owner. One take at a time, at most 3 of the
approved words; a respelled word needs a new approval. Then transcribe the take by listening to it, with a time per word; a file made by aligning the script to the sound always matches.
```bash
.venv/bin/python $C voice --script drafts/<slug>.script.md --transcript working-files/take1.transcript.words.json \
    --audio working-files/take1.mp3 --timings working-files/<slug>.words.json
```
After the sound is set (about -15 LUFS, a short silence at the end), run it again on `<slug>.mp3` with `--final`.
Done when: it passes, and `<slug>.mp3` and `<slug>.words.json` are in `working-files/`. "Could not check" is not a pass.

### 3. Pick the look
Open [references/looks.md](references/looks.md). Not the look of the previous Short.
Done when: the look fits what the Short compares or shows, and you can say in one line how the picture differs from the last three.

### 4. Write the spec
Copy the closest `examples/looks/<NN>-<look>.json` to `working-files/<slug>.json`, then replace every word, number and time with this Short's own.
Fields: [references/spec.md](references/spec.md).

- **The first frame is the hook, fully drawn:** the headline and one element that carries the conflict (the failing row, the running
  timer). The headline says the same as the first spoken line. No logo, title card or empty build-up.
- **Everything else comes in one piece at a time,** in the order of the story: cause, effect, payoff. Use the word timings.
- **Something that matters changes every 1.5 to 3 seconds,** something bigger every 5 to 7. Moving captions don't count.
- **One picture that develops,** not a row of slides. Reusing an earlier Short's cards and states with new labels is the sameness that
  YouTube refuses: draw it again.
- **Every number and name on screen** is in the script. An invented one carries the word "example".
- No dashes on screen, and no claim the voice doesn't make.

Done when: each spoken sentence has its change on screen, and nothing waits longer than 3 seconds.

### 5. Render
```bash
R=.claude/skills/video-shorts/scripts
.venv/bin/python $R/check_short.py same working-files/<slug>.json      # now also the picture, the look, the thumbnail
.venv/bin/python $R/check_short.py frames working-files/<slug>.json    # text outside its card or the safe area; after the render also still stretches
.venv/bin/python $R/render_short.py workspace/active/short-<slug>/working-files/<slug>.json --still 0,3.5,12   # test frames, seconds
.venv/bin/python $R/render_short.py workspace/active/short-<slug>/working-files/<slug>.json                    # the video
```
`render_short.py` checks the layout first and refuses a spec that breaks it: cards outside the safe area or on top of each other, slanted
or short arrows, text under 28 px, long headers and captions. Fix the spec; `--no-lint` is only for Shorts older than the check. A
warning about a caption that is too short on screen: split it, or merge a short neighbour.

Then look at the frames yourself: the checks can't see an icon that sticks out, or a picture that says something wrong.
Done when: both checks pass, also after the render, the frames are clean, and `<slug>.mp4` is as long as the voiceover.

### 6. Thumbnail
Add a `thumbnail` block to the spec, with the fields at the top of `render_thumbnail.py`:
```bash
.venv/bin/python $R/render_thumbnail.py workspace/active/short-<slug>/working-files/<slug>.json
```
- `hero` is the one word or number that carries the tension, exactly as the video has it. `lines` lead up to it in 2 to 5 words.
- It makes the promise of the first spoken line. It doesn't repeat the title: the title holds the search words.
- The small figure is a simple version of this Short's own picture.
- It differs from the last three in figure, colour of the hero or shape of the headline.
- No "SHOCKING", no "!!!".

Done when: `<slug>-thumb-small.png` reads at a glance. If you have to squint, cut words.

### 7. Review
Never by the one who made it. A fresh reviewer gets, and nothing about your reasons:
- the approved script and the word timings
- frames in order with their seconds, the first one included
- both thumbnail sizes
- the first frames and thumbnails of the last three Shorts

It checks: the hook at the first frame, the pace, words and numbers against the script, the safe area, and whether this looks like an
earlier Short with new labels. Fix what it flags, at most 3 rounds.
Done when: it passes, or the open findings are in your report.

### 8. Report
The paths of the video, the thumbnail and the spec; the look and how it differs from the last three; warnings; open findings; and what
the owner should watch for: captions in sync, and nothing important under YouTube's buttons.
Done when: the owner can decide from the report which seconds to watch.

## Upload text

`artifacts/<slug>.upload.md`: one heading per field, in the order of YouTube Studio. What goes in a code block is for pasting.

Title · Description · Thumbnail · Playlists · Audience · Paid promotion · AI use · Automatic chapters · Featured places · Automatic
concepts · Tags · Language and captions · Recording date and location · License · Embedding · Subscriptions feed · Shorts remixing ·
Category · Comments and ratings · Like count · After publishing (comment to pin, related video)

- **AI use:** tick "Altered or synthetic content" for a synthetic voice.
- **Description:** no `identity.disclaimer`; the channel's own description carries it.
- Title, description, tags and the comment to pin go in code blocks.

The owner uploads, or a script does after `approve.py ask upload <folder>` and the owner's yes, on the planned day. A changed file, time
or privacy needs a new yes. Never several at once, and never delete a weak Short
to upload it again. Then it gets its row in `workspace/tracking/shorts-log.md`,
and its folder moves to `workspace/published/shorts/<date>-<slug>/`.

## Not in this skill

Choosing the topic, writing the script, setting the target, publishing.
