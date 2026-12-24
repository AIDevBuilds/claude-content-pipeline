# Looks and choreography

`"look": "<name>"` in the spec picks the outer frame from `assets/looks.json`. `{"preset": "<name>", ...}` picks one and changes single
values. `video.looks` in config can change a look for the whole channel. Every new Short has a look; specs without one keep the
older light style, so old Shorts render as they were.

The same in all looks: the badge, the serif headline, the colour family. Different: background, window, where the headline sits,
captions, card style.

| Look | Frame | Suits | Cards |
|---|---|---|---|
| `console` | Dark app window, headline inside | A table of results, two numbers side by side | outline |
| `cards` | Paper headline card on a board | Stacked layers, with `row` cards | index |
| `monitor` | Dark grid, headline in the middle | A running timer, one number under pressure, bars | outline, dark palette |
| `tabs` | Two browser tabs, headline in the middle | Before and after, run 1 and run 2 | outline |
| `ci` | Browser window on top, headline below | A pipeline or checklist, with `steps` rows | outline |
| `terminal` | Terminal on top, headline below | Two lanes compared, typed output | outline, dark palette |
| `poll` | Badge and headline centred | A design question, with `poll` rows | outline |
| `number` | One giant number | A number that surprises | outline |
| `glowflow` | Night grid, headline at the bottom | Explainer: a flow | glow |
| `hubapp` | Light app, dark cards around a centre | Explainer: one thing and what it talks to | dark |

- **Which kind:** `glowflow` and `hubapp` for explainers that reach a wider audience, the others for a decision and its cost. The
  share of each is `positioning.youtubeMix` in config.
- **Rotate.** Never the look of the previous Short; the renderer warns.
- **Captions** start with the voice, not on the first frame. A line that must be there at the start is a `tag`.
- **Dark looks:** `table` rows are always drawn in dark text. Give them a light `bg`, or use a `log`.

## Moving it like an editor

The first frame holds the headline and one element with the conflict. From there:

| To show | Use |
|---|---|
| Cards arriving one by one | `stagger` on the state, `enter` on the card |
| A part coming out of the whole | `from`: the card grows out of another card |
| Something reaching the next step | A new edge plus `delay` on the new card: the arrow draws first, the card lands as it arrives |
| A flow that keeps going | A packet with `repeat` |
| A verdict | A pill or a step that changes, a `stamp` tag |
| A number growing | `count`, or `steps` for jumps |
| Evidence | A log with `newestFirst`, lines lit by `marks` as the voice names them |
| A choice or a click | `cursor` with `click` at the moment something changes. A cursor that only points is filler |
| The payoff | `camera` leans in, and is back before the end |

If only the caption says it, it isn't on screen yet.
