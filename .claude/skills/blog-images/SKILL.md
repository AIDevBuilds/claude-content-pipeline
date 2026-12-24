---
name: blog-images
description: Use when an article, newsletter or social post needs a diagram, cover, card or infographic, or for "generate images for this post". Makes on-brand SVG and PNG files from code and templates, never with an AI image model. Not for YouTube thumbnails; that is video-thumbnail.
model: claude-sonnet-5-6
---

# Blog images

Images from an AI model drift: another palette, other line work, another feel each time. These are drawn from code with a
fixed palette and fixed layout rules, so every image looks like part of one set. Keep it that way, even when an image model
is available.

`<piece>` below is the folder of the article or post, `workspace/active/<type>-<slug>/`. If `output.contentDir` in config names another folder than `workspace/`, use that.

**Setup, once per machine:** `./setup.sh` from the repo root. It creates `.venv` and checks the cairo library
(`brew install cairo`, or `apt-get install libcairo2`).

## Read first

1. `config.json`: `brand.diagram`, `brand.mark`, `output`. Every colour comes from there; a missing one is reported, not invented.
2. The approved text the image belongs to. Every fact on an image is published content: it must be in that text or in a
   checked source.

## Steps

### 1. Decide whether it needs an image
Yes, when the idea has a shape: a stack, a pipeline, two things side by side, a decision, a list of parallel items. No, when
the prose already does the job. An article usually gets one hero image and up to two diagrams; more means too many ideas.
Done when: each image has a place and one sentence on what it shows that the text can't, or the answer is "no image".

### 2. Pick the kind

| The idea is | Make | Guide |
|---|---|---|
| 4 to 8 parallel items | Card grid, from a JSON spec | [references/cardgrid.md](references/cardgrid.md) |
| A choice between two options | Split panel, same template | [references/cardgrid.md](references/cardgrid.md) |
| An article's cover | Cover, same template | [references/cardgrid.md](references/cardgrid.md) |
| Steps in order, with a gate or a loop back | Flow, from a JSON spec; can be animated | [references/flow.md](references/flow.md) |
| Anything else: a stack, layers, a request path | SVG by hand | [references/palette.md](references/palette.md) |

Done when: one kind is chosen and only its guide is open.

### 3. Write the spec or the SVG
- Blog diagrams use the light palette (`brand.diagram.light`, falling back to `brand.diagram`); dark only when the author asks.
- Sizes for SVG by hand: hero 1600x840; inline 1200x675, taller for a vertical stack.
- Label things on the diagram. If it needs a legend, it shows too much.
- Symbols are simple shapes (arrow, dot, bracket) or Lucide line icons from `assets/icons/lucide/`, in a palette colour. No emoji,
  no icon fonts.
- Too much text for the template: cut an item or split the image, and say so. Never shrink the type to make it fit.

Done when: the file is in `<piece>/working-files/` and every number in it is in the approved text.

### 4. Render it
For SVG by hand (the guides hold the commands for cards and flows):
```bash
.claude/skills/blog-images/scripts/render_svg.sh <piece>/working-files/<slug>.svg <piece>/artifacts/images/<slug>.png 1600
```
An error about text that doesn't fit is about the text: shorten it and render again. Create `artifacts/images/` first if it isn't there. The
source stays in `working-files/`, so the image can be changed later.
Done when: the PNG exists and the command exited 0.

### 5. Look at it at reading size
Read the PNG and judge it at about 700 pixels wide, as it appears in an article or a feed.
Done when: every label reads at that size, nothing is cut or overlaps, and each arrow points the way the text says.

### 6. Place it
Add `![alt text](../artifacts/images/<slug>.png)` at its spot in `<piece>/drafts/draft.md`, relative to the draft's own folder. The alt text says
what the image shows, in 8 words or more, for someone who can't see it.
Done when: the link opens from the draft's folder.

### 7. Report
List each image: file, place, alt text, and any wording the author hasn't seen yet.
Done when: the author can approve or refuse each image from the list alone.

## Where images live
- The images stay in the folder of their piece, also when it moves to `workspace/published/`. An article sorts them:
  article diagrams at the top of `artifacts/images/`, then `x/`, `linkedin/`, `newsletter/` and `social/` (more than one platform).
- An image for a post about an archived article goes straight into that article's platform folder.
- Banners go to `<output.brandDir>/banners/`, when it is set.
