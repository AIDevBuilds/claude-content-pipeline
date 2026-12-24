# Flow diagrams

A fixed template for processes: numbered step cards with icon tiles, dashed arrows
from each step to the next, curved arrows for rework, and chips for gates and checks
(an optional legend is off by default). One spec gives a PNG for X, LinkedIn or an
article, an interactive HTML page for the blog or website, and with a motion style a
looping GIF or MP4.

```bash
.venv/bin/python .claude/skills/blog-images/scripts/render_flow.py \
    <piece>/working-files/<slug>.flow.json <piece>/working-files/<slug>.html --png <piece>/artifacts/images/<slug>.png \
    [--gif <folder>/flow.gif --gif-width 1200] [--mp4 <folder>/flow.mp4]
```

The spec format is documented at the top of `scripts/render_flow.py`; a worked
example is `examples/flow-example.json`. Keep the spec next to its outputs, the same
way the card-grid specs are kept: it is the editable source.

## When to use it
- The idea is a sequence where order matters and at least one step can send work
  back (a review loop, a retry, a rollback), or a person signs off at a gate.
- 4 to 10 steps. Past 10, split it or drop the detail into the article.
- Not for lists of parallel items (use the card grid), two-way choices (split panel)
  or layered stacks (hand-written SVG).
- Now and then, not on every post: an article diagram, an occasional explainer.

## Sizes
- `landscape`, 1600×900: article inline, X, newsletter. Default. `columns` 4 or 5.
- `portrait`, 1080×1350: LinkedIn and X feed. 2 columns.
- Rows snake (row 2 runs right to left) so each row ends where the next begins and
  every "next" arrow is short. Set `"snake": false` for left-to-right rows joined by
  an elbow.

## Motion (GIF and MP4)
For an occasional animated post, add `"style"` to the spec and render with `--gif`
(and `--mp4` if wanted). The flow plays once per loop: each step lights up in turn
(a glowing border in its colour) and a glowing packet runs the arrow to the next step
just before it lights; loop arrows get a packet in the second accent; the dashes on
every arrow creep forward. Columns sit further apart with motion on, so arrows are long
enough to watch. **Glow is the
house style for animated flows**; track stays available when the
author asks for a light version. Further polish is done the first time one is posted.
- `"style": "track"`: light paper palette. A rail runs under each row and turns at the
  sides; label pills ride it (`"moving"`: 2 to 6 short labels, such as the pieces of
  content passing through the flow).
- `"style": "glow"`: dark palette (`brand.diagram`). A thin lit line under the rows with
  glowing dots running along it (`"dots"`: 1 to 6). Uses `brand.markDark` from config
  for the badge if set, since a line-only mark disappears on a dark canvas.
- Each mover covers the whole track once per loop, so the GIF loops without a jump.
  The loop length follows the track length (8 to 16 s); the default is 10 fps.
- `--gif-width 1200` for landscape, 1080 for portrait. With the pulse, a 6 to 8 step GIF
  is about 1 to 1.7 MB and 12 steps about 2.3 MB; fine for X and LinkedIn. The GIF
  palette always keeps the brand colours. The PNG (`--png`) is a still: no lit step and
  no packet, for places that don't animate; readers who ask for reduced motion see the
  same still on the live page.
- Motion needs the snake layout (`"snake"` left on). `"two_tone": false` keeps every
  glow dot in the first accent (default: alternating blue and orange).
- Motion adds space under the rows, so a spec that fits as a still can overflow with
  motion on; drop the `note` or a line of text.

## Content rules
- Same rules as the card grid: the title is a claim, the subtitle (optional) is the
  label; every fact comes from the article or a verified source; the `note` is the
  one takeaway, or "Sources: ..." (rendered small) on a mechanism explainer.
- **Colour means one thing.** `kind`: `a` for the default actor (an agent, a service),
  `b` for the other (a person, a gate), `ok` for the end state, `muted` for a step
  that is context only. Two accents at most, as in palette.md. **No legend row by
  default**: put the meaning on the card itself with a chip
  ("You approve", "You sign") and on the loop arrow's label. `legend` still works for a
  still diagram that needs one, and is then checked (every colour and the loop arrow).
  `highlight` marks one or two steps the post is about, not every step.
- Each step: a title of one or two words, one line of `text`, and optionally a
  `check` (what must be true to leave the step, in green) and a `chip` (a gate or a
  role, top right). Keep the structure the same across steps where possible.
- `detail` is for the interactive page only: a sentence or two shown when a reader
  clicks the step. The PNG never shows it, so nothing the image needs goes there.
- `edges` are the extra arrows (rework, retries), one or two per diagram, never crossing
  a card. Three routes are allowed: within one row (an arc over it), between two cards
  stacked one above the other (a short line beside the "next" arrow), or between cards
  in the outer left or right column (a curve round the side). Anything else stops with
  an error naming the two cards; reorder the steps or change `columns`. With motion on,
  only a first-row arc or a stacked pair is allowed, since the moving line runs through
  the other places. A side curve carries no label (no room; explain it in the legend),
  one arc per stretch of a row, and a loop never repeats a "next" arrow (it goes back or
  skips ahead). `"solid": true` on an edge draws it unbroken.
- Icons follow the card-grid process: `icon-map.json` first, then `pick_icon.py`.
  Every step has one.
- **Style only.** The layout is inspired by diagrams seen elsewhere. Never copy the
  content, wording or structure of anyone else's diagram.

## Checks
The PNG is rendered in headless Chromium at the fixed size. The script stops with the
reason instead of cropping when: the content is taller or wider than the canvas; a
card's text, or a long word in it, overflows; a chip is wider than its card; the title
runs under the mark or pushes it off; a loop label sits on a card, a chip, another
label or off the canvas; a loop arrow runs under a chip.
It also stops on a spec it can't draw cleanly (see edges above), a bad `columns` value,
or a legend that misses a colour, the loop arrow or a label. Always look at the PNG anyway.

`config.json` is read from the repo the skill lives in, then the current folder, then
above the spec. Spec text is escaped, so any characters are safe in it.

The HTML page is self-contained (fonts from the system, icons and mark inline), works
offline, goes to one column below 760 px, opens a step on click or Enter, and lights
a step's arrows on hover or keyboard focus.
