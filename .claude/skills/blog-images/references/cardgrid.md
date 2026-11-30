# Card-grid infographics

A fixed template for list-shaped ideas: numbered cards in a grid, a title band and a
one-line takeaway. Built for the LinkedIn and X feed, where a tall image that reads
at phone width earns more attention than a landscape diagram.

```bash
python3 .claude/skills/blog-images/scripts/render_cardgrid.py \
    blog-data/images/specs/<slug>.json blog-data/images/<slug>.svg
.claude/skills/blog-images/scripts/render_svg.sh \
    blog-data/images/<slug>.svg blog-data/images/<slug>.png 1080   # 1600 for landscape
```

Keep the JSON spec in `blog-data/images/specs/`; it is the editable source, the same
way the SVG is for hand-written diagrams. The spec format is documented at the top
of `scripts/render_cardgrid.py`.

## When to use it
- The idea is a list of 4 to 8 parallel items: kinds, failure modes, steps, checks.
- Each item can be said in a heading plus two short lines.
- Not for flows (use the flow template, references/flow.md), two-way comparisons
  (the split panel below) or stacks (hand-written SVG).

## Sizes
- `portrait`, 1080×1350: LinkedIn and X posts. Default. 2 columns, up to 8 cards.
- `landscape`, 1600×900: blog inline or hero. 4 columns.

## Content rules
- The title is a claim (the post's hook); the descriptive label goes in the subtitle.
- Show the *what*, keep the *how* (worked example, code, procedure) for the article,
  so the image earns a click instead of replacing the read.
- Every card carries the same structure (same labels, same line count where possible),
  so the grid reads as one comparison.
- Lines stay under about 45 characters; the script wraps, but two wrapped lines per
  card is the limit before it reads as dense.
- Two accents maximum, as in palette.md. `tone` per card: `a`, `b`, or `muted` for a
  neutral case. `labels` colours a "Label:" prefix with the same tones, so the
  colour key lives on the cards themselves and no legend is needed.
- The footer is the post's one takeaway, in a single sentence. Exception (set 6 Nov
  2026): on a concept explainer (how something works inside, with claims taken from
  docs or a paper) the footer names the public source instead, for example
  "Sources: PostgreSQL docs (MVCC, vacuuming, hot standby)." The image travels
  without the post text, and a mechanism claim invites "says who?". Tradeoff and
  opinion cards keep the takeaway. A footer starting with "Source" or "Sources" is
  rendered small (12 px, like fine print) and regular weight: it is there for anyone who challenges a claim, not to be noticed, and is not the
  takeaway (set 22 Nov 2026); a takeaway footer stays large and bold.
- Every fact on a card must come from the article or a verified source; the card
  is published content, under the same no-invented-facts rule as the draft.
- Icons are optional (`"icons": true` plus `"icon": "<name>"` per card). They are Lucide
  line icons (ISC licence) stored in `assets/icons/lucide/`, drawn in the card's tone.
  How to pick them:
  1. **Check `assets/icons/icon-map.json` first.** A concept that already has an approved
     icon always uses it, so "retrieval" looks the same in every post.
  2. **For a new concept, search:** `python3 .claude/skills/blog-images/scripts/pick_icon.py search "<words>"` lists Lucide
     icons whose name or tags match. Search only suggests; it does not decide.
  3. **Apply the fit test:** the icon must show the card's *mechanism or object* (a lock
     for access control, a wrench for tool calls), recognisable at 40px without the
     heading. Reject icons that only match a word ("rate" in "vibrate"), that are
     decorative (sparkles, rockets), or that could stand for several cards in the
     same image.
  4. **No icon is better than a wrong one.** If any card has no clear match, render
     the whole image without icons; a mix of icons and gaps looks unfinished.
  5. **Show the choices before rendering:** list card -> icon -> one-line reason for the
     author to approve, then record each new one with
     `python3 .claude/skills/blog-images/scripts/pick_icon.py approve "<concept>" <icon> "<reason>"` (downloads the icon
     from lucide-static 0.460.0 if it isn't local).

## Defaults for social posts (updated 27 Nov 2026)
Every social image uses `"theme": "paper"` and `"icons": true`. Icons stay on unless one
card has no clear match, in which case the whole image goes without. The framed light
layout below is still available (`"theme": "light", "frame": true`) when the author asks
for it.

**Which image type, by content (set 27 Nov 2026).** Simple images stay the default for
X, LinkedIn and the blog: the card grid for a list, the split panel for a choice, the
cover for an article. When the post explains a process (steps in order, a gate where
someone signs, work that loops back), make an animated flow instead: `render_flow.py`
with `"style": "glow"` (see flow.md). Decide per post from the content, not by rota;
the animated ones are occasional.

## Paper layout (default)
`"theme": "paper"` builds on the light palette with `brand.diagram.paper` from config: a
tinted canvas, cards a shade lighter, no dark bands. Top: one eyebrow line on the left
(`eyebrow_left · eyebrow_right`), the brand mark (`brand.mark` in config: a square PNG, SVG or JPEG,
ideally with a transparent background) large in the top-right corner, and the two-tone headline in the
serif `titleFont`, wrapped so it stops short of the mark. Bottom: a thin line, the X
handle on the left (the mark already shows the brand name; "brand · handle" when no mark is set)
and the blog URL on the right.
- With no `brand.mark` set, the layout works the same without the mark.
- Newsletter cards use the same paper theme, in the landscape size.
- The mark is read from the path in config, never from this skill folder.
- Text is measured from the installed fonts when Pillow and fontconfig are present, and estimated otherwise, so a spec that fits on one machine may need a shorter tag or title on another. Always check the PNG.

## Framed light layout
`"theme": "light", "frame": true` gives the house style: a dark top band
(`eyebrow_left` = series, `eyebrow_right` = topic), a two-tone headline (`title` plus
`title_accent`), a divider, the cards, a one-line takeaway, and a dark bottom band with
the brand line and blog URL from config in italics.
- The brand line (brand name and X handle) comes from config automatically.

## Split panel (`"layout": "split"`, added 27 Nov 2026)
For posts about a choice between two options (local vs shared counters, FIFO vs LIFO).
Exactly two cards side by side with a "vs" mark between them; no numbers (they are
alternatives, not steps). Each panel: heading and icon, a first line in the accent
(use `"lead": true`) saying what the option is, then 3 or 4 short lines (what it costs,
what it gives), and a bottom tag saying when to pick it. Row n of both panels starts at
the same height so the two read across as a comparison. Works in any theme; use paper.
Every line after the lead gets a marker: a dot in the panel's colour by default, or the
line's own icon when written as an object, e.g. `{"text": "No extra call per request",
"icon": "circle-check"}` (`circle-x` for a cost, or any approved icon). A tick (`circle-check`) is drawn in
`accentSuccess` and a cross (`circle-x`) in `accentDanger` from config, in both panels;
other icons take the panel's colour, or set `"tone"` on the line (`good`, `bad`, `a`, `b`
or `muted`). The lead line stays plain text. `labels` colouring works on split lines too. Use icons when
the lines are gains and costs; dots otherwise. Don't mix the two in one panel.
Keep both headings to one or two words: the body of both panels starts below the taller
heading, so a long heading on one side leaves a gap under the other.

## Article cover (`"size": "cover"`, paper theme only, added 27 Nov 2026)
1600x840 banner for the article on the blog, Medium, Dev.to and the newsletter header:
eyebrow (series · topic), the mark top right, the title as large as fits in up to four
lines (`title` dark, `title_accent` in the accent), an optional `subtitle`, and an
optional `visual` row of up to 4 icon tiles joined by arrows that sketches the article's
idea in one glance:

    "visual": [{"icon": "list-checks", "label": "Checker: clean", "tone": "a"},
               {"icon": "package", "label": "Boot alone", "tone": "b"},
               {"icon": "circle-x", "label": "Fails", "tone": "b"}]

Labels stay short (at most two lines of about 11 characters; a longer label, a fifth tile,
a title past four lines or a subtitle past two lines stops the render with an error). The cover's promise matches the
title; the tiles show the idea, not the answer the article gives. Render the PNG at 1600.
