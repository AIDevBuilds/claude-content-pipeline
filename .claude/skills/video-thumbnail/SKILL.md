---
name: video-thumbnail
description: Use when a YouTube video's thumbnail text is decided and the image is needed, or for "generate the thumbnail for this video". Renders a branded 1280x720 PNG from a fixed HTML template, never with an AI image model. Not for blog or social images; that is blog-images.
model: claude-sonnet-5-6
---

# Video thumbnail

A channel's thumbnails have to look like a set. An AI image model changes style between runs; a fixed template with text slots
doesn't. Keep it that way, even when an image model is available.

Paths below use `workspace/active/video-<slug>/`, the video's folder. If `output.contentDir` in config names another folder than `workspace/`, use that.

**Setup, once per machine:** `./setup.sh` from the repo root creates `.venv` and fetches Chromium. The template, the font and an
example (`examples/example-output.png`) are in this folder.

## Read first

1. `config.json`: `brand.thumbnail` and `identity.brandName`. A new colour or brand name goes there, never into the template.
   Positions and sizes belong in `assets/template.html`.
2. `workspace/active/video-<slug>/artifacts/youtube-seo.md`: the overlay text and visual direction, already decided. If the file doesn't exist, stop and have
   it written first (`video-scriptwriter`): a thumbnail made apart from its title works against it.

## Steps

### 1. Check the text
- **Title:** two lines at most, 2 to 4 words each. A headline, not a sentence.
- **Highlight:** the one phrase that carries the tension.
- **Not the video's title again.** The title carries the search words, the thumbnail carries the hook.
- **No hype:** no "!!!", no "SHOCKING". The channel's credibility is the product.
- **Badge number:** a real number from the video, such as bugs found or minutes taken.

Done when: each line follows these rules, and the badge number is in the script.

### 2. Pick the right-hand panel
- **Code**, when the payoff is one line: 4 to 6 short lines, 10 at most, with the bad line marked (`bugline`).
- **Screenshot**, for a face or a real editor window.

Done when: one of the two is chosen.

### 3. Render it
Write the settings to `workspace/active/video-<slug>/working-files/<video>.thumb.json`:
```json
{"video": "01", "tag": "SYSTEM DESIGN", "prefix": "// when the cache lies", "title": "STALE\nREADS", "highlight": "STALE",
 "subtitle": "Cache-aside · TTLs · invalidation", "tools": ["Redis", "PostgreSQL", "Python"], "active-tool": "Redis",
 "badge-number": "2", "badge-label": "fixes\nshown",
 "code": "def get(key):\n  v = cache.get(key)\n  if v is None:\n    v = db.read(key)\n    cache.set(key, v)\n  return v",
 "bugline": "cache.set(key, v)"}
```
```bash
.venv/bin/python .claude/skills/video-thumbnail/scripts/render_thumbnail.py --spec workspace/active/video-<slug>/working-files/01.thumb.json
```
Each key is also a command-line option (`--title "..."`), and an option wins over the file.
Done when: `workspace/active/video-<slug>/artifacts/images/thumbnail-<video>.png` exists at 1280x720.

### 4. Look at it at real size
Read the PNG and judge it at about 320 pixels wide, as most viewers meet it. If the headline doesn't read, cut words; the font
stays as it is.
Done when: the headline and the highlight read at that size.

### 5. Report
Give the path, the exact text used, and one line on how it holds up small.
Done when: the author can approve it from the report and the image.

## Leave these as they are
They look like mistakes and aren't:
- It renders at double size and is scaled down to 1280x720, so YouTube skips its own softer scaling.
- The background grid and glow are off: fine lines and gradients use up YouTube's small JPEG budget and blur the headline.
- The headline has a hard outline, not a soft shadow, because soft shadows smear when compressed.
