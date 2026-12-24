# Which model does what

The main session runs on whatever you choose with `/model`. Every agent and most skills that do
real work are pinned with a `model:` line in their own file, so the pin applies whatever the
main session uses. Change a pin by editing that one line. Work where one wrong claim costs
credibility runs on **Opus**; searching and filling templates runs on **Sonnet**.

## Opus (pinned)

| Where | Type | Why Opus |
|---|---|---|
| `copy-reviewer` (`claude-opus-5-6`) | agent | The independent gate for every post, article and script. Catches wrong technical claims, honest-framing slips and content-limit problems. |
| `blog-writer` | skill | Articles and social copy; voice, accuracy and altitude. |
| `video-scriptwriter` | skill | Video and Short scripts. |

## Opus, launched per task (no file to pin)

| Task | How |
|---|---|
| Voice review (take vs approved script, max 2 rounds) | fresh agent launched with model Opus |
| Visual review of a Short (frames, max 3 rounds) | fresh agent launched with model Opus |
| Trend research for formats (e.g. what works in Shorts now) | fresh agent launched with model Opus |

## Sonnet (pinned: `claude-sonnet-5-6`)

| Where | Type | Why Sonnet is enough |
|---|---|---|
| `topic-scout` | agent | Searches and summarises; you pick the topic, and `copy-reviewer` checks the claims later. |
| `video-scout` | agent | Same, for videos. |
| `blog-images` | skill | Deterministic SVG templates; layout work, not judgment. |
| `video-thumbnail` | skill | Fixed HTML template render. |
| `video-shorts` | skill | Writes the diagram spec and renders; the Opus visual reviewer checks the result. |

Start the three skills in a fresh chat. Changing the model in the middle of a long chat makes
Claude read the whole chat again.

## Built-in agents

`general-purpose` uses the main session's model unless `CLAUDE_CODE_SUBAGENT_MODEL` names another,
for example in the `env` block of `.claude/settings.local.json`. A `model:` line in an agent file, or
a model named when the agent is started, comes first. `Explore` and `Plan` ignore that variable.

## When to switch the main session to Opus yourself (`/model`)

- A long drafting session where you go back and forth on one article or script.
- Anything touching the content limits that is not covered by a skill.
- Debugging something subtle in the pipeline code.

## Changing a pin

Changing `copy-reviewer`'s model changes the judge every draft passes through. Run
the evals in [`evals/copy-reviewer/`](../evals/copy-reviewer/README.md) before and
after, and keep the change only if no case that should fail gets through.

Last updated 24 Dec 2026.
