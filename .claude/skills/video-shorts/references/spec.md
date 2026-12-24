# The spec: every field

One JSON file per Short. Start from `examples/looks/`, and look a field up here. The exact types are at the top of `src/Short.tsx`.

- [Basics](#basics)
- [Cards, arrows and states](#cards-arrows-and-states)
- [Overlays](#overlays)
- [Where things may sit](#where-things-may-sit)

**Rules for all fields.** The canvas is 1080 x 1920. Times are seconds, `at` is when a thing appears and `until` when it goes.
Anything at 0 is fully drawn on the first frame. **Tones:** `a` accent, `b` problem, `ok`, `warn`, `muted`, `dark`.

## Basics

| Field | Holds |
|---|---|
| `eyebrow` * | Series name |
| `text` * | The exact spoken words |
| `headers` * | `[{at, title, accent?, accentAt?}]`, two lines at most. `==word==` marks a word in the `cards` look |
| `nodes` *, `states` * | The picture, see below. Use `{}` and `[{"at": 0, "nodes": {}}]` when the overlays are the picture |
| `audio`, `timings` | Voiceover and word times, paths from the repo root. The word count must equal `text` |
| `duration` | Seconds, only without `audio` (a silent sample) |
| `chunks` | Captions of 2 to 4 words, 19 characters at most, covering `text` exactly |
| `emphasis` | 1 or 2 key words to colour in the captions |
| `look` | See the looks guide (step 3 of the skill) |
| `source` | One line under the headline naming the public source, `**bold**` allowed |
| `out` | Another path for the video. Default: next to the spec |
| `thumbnail` | See the top of `scripts/render_thumbnail.py` |

\* always needed.

## Cards, arrows and states

**`nodes`:** `{id: {icon, label, sub?, tone?, mono?, pill?, num?, kind?, controls?}}`. Icons are the files in `assets/icons/`; a new one is
approved through `blog-images` first.
- `pill: {text, tone}` shows in the `glow`, `dark` and `index` styles, `num` ("01") only in `glow`.
- `kind: "hub"` is the centre of a hub picture. `kind: "tile"` is a big letter or value with `sub` below it.
- `controls: ["Launch", "Replay"]` draws buttons in a dark card; `active` in a state lights one.

**`states`:** `[{at, nodes: {id: {...}}, edges?, stagger?}]`. A card moves from one state to the next, a new one pops in, a missing one fades.
- Position: `x`, `y` (the centre), `w`, `h?`, `row?` (wide card, icon left).
- May change per state: `tone`, `label`, `sub`, `pill`, `opacity`, `glow`, `active`.
- Entrance: `enter` (`pop`, `up`, `down`, `left`, `right`), `from` (id of the card it grows out of), `delay`. `stagger` brings new cards in one
  by one, in the order listed.

**`edges`:** `["a", "b"]` or `["a", "b", {tone?, glow?, width?, dash?, route?, dy1?, dy2?}]`. `route: "elbow"` for a fan-out, `"curve"` for hub
pictures; `dy1` and `dy2` shift where a curve leaves and lands.

**`packets`:** `[{path: [ids], start, end, blocked?, until?, repeat?}]`, a dot along the arrows. `blocked` ends in a stop mark.

## Overlays

| Field | Shape |
|---|---|
| `chips` | `[{node, text, at, until?, dx?, dy?, between?: [a, b], toneAt?}]`. `between` centres it in the gap and follows both cards |
| `badges` | `[{node, icon, at, until?, tone?}]`, a round mark on a card's corner |
| `notes` | `[{at, until?, y, text, mono?, flipAt?}]`, one line, 34 characters at most |
| `dividers` | `[{at, until?, x, y1, y2}]`, a dashed upright line |
| `groups` | `[{at, until?, x, y, w, h, label?, tone?, keys?, march?}]`, a dashed boundary. `keys` reshape it, `march` makes the dashes crawl |
| `meters` | `[{at, until?, y, value, label, caption, threshold?, x?, w?, tone?, percent?}]`, `value` from 0 to 1 |
| `bigs` | `[{at, until?, x, y, w, size, text or count or steps, tone?, font?, align?, label?, labelTone?, glow?}]`. `count: {from, to, dur, format?: int or clock, suffix?}`; `steps: [{at, text, tone?, label?}]` jump. `font`: `mono`, `serif`, `sans` |
| `rows` | `[{at, until?, x, y, w, style, columns?, title?, bg?, size?, rows}]`, `style`: `table`, `steps`, `poll` |
| a row | `{text, sub?, at?, tone?, toneAt?, cells?: [{text, tone, at?}], status?, statusAt?, timeline?: [{at, status}]}`. `status`: `ok`, `bad`, `off`, `run`. A step shows its `sub` only when `bad` |
| `bars`, `kind: "columns"` | `{at, until?, x, y, w, h, kind, values, label?, hotFrom?, stagger?, grow?, threshold?, thresholdLabel?, max?, settle?: {at, values}}`. Same `max` puts two sets on one scale |
| `bars`, `kind: "lanes"` | `{at, until?, x, y, w, h, kind, lanes: [{label, value, text, tone?, at?, dur?, count?, suffix?, fillAt?}], limit?: {value, label, at?}}`, `value` from 0 to 1 |
| `logs` | `[{at, until?, x, y, w, h?, title?, style?, size?, cps?, caret?, newestFirst?, lines: [{at, text, tone?, stamp?}], marks?: [{at, until?, lines: [index], tone?}]}]`. `style`: `panel`, `rule`, `plain`, `dark` |
| `tags` | `[{at, until?, x, y, w, text, hot?, style?, size?, tone?}]`, a whole line, never a fragment. `style`: `bar`, `bar-light`, `rule`, `pill`, `stamp` |
| `checklists` | `[{at, until?, x, y, w, h?, title, sub?, dark?, items: [{text, activeAt?, doneAt?}]}]` |
| `grids` | `[{at, until?, x, y, cols, count, size, gap, red?, stamps?, marks?, glows?}]`, tiles counted from 0. `tiles` in the last three: a list, `all`, `red` or `rest`; a glow can `pulse` |
| `cursor` | `[{at, x, y, click?, hide?}]` |
| `camera` | `[{at, x, y, scale, dur?}]`, everything but the captions |

A bar with an `at` below 0 has already started on the first frame.

## Where things may sit

YouTube's buttons and texts cover the rest of the picture. "Render" means the renderer refuses it, "frames" that
`check_short.py frames` finds it in the real picture.

| What | Limit | Checked |
|---|---|---|
| Cards | x 72 to 920, y 290 to 1440, never overlapping | Render |
| Any text | y 262 to 1450, not past x 920; to x 48 only while the camera pushes | Frames |
| Text in a card, log, tag or checklist | Inside it, and never on other text, except a `stamp` | Frames |
| Glows, badges and the cursor | Not past x 920 | No |
| Overlays | Above the caption row of the look (`caption.y`), clear of the headline | Render, with a look |
| Window frames of a look | x 48 to 944 | Render |
| Text | 28 px or more. Pills have a fixed size, 20 to 28 px: never put the point in one | Render, not pills |
| Text inside `glow` and `dark` cards | One line each for label and `sub`. The pill needs about 44 px below them, a row of `controls` about 52 | Frames |
| The label of a `hub` | About 17 px a letter, within its width | Frames |
| Arrows | Straight across or down, or a `route`; 70 px or longer | Render |
| Camera | `scale` 1.15 at most, back before the last 0.4 s | Render |
| A card without `row`, `outline` style | About as high as it is wide (0.85 times without a `sub`); a lower card needs `row` | Frames, but not the icon |
| Stillness | Nothing but captions moving for 3 s | Frames, on the video |
| Captions | On screen 0.5 s plus 0.3 s a word | Warns |
