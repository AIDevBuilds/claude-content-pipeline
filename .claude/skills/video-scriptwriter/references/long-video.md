# A long video

Saved as `script.md` in `workspace/active/video-<slug>/drafts/`.

## Packaging comes first

Write the title, the thumbnail text and the first 30 seconds together, before the script. They are one promise in three parts: the
thumbnail shows the tension in 3 to 6 words, the title names the topic, the opening confirms that the viewer clicked the right video. If the topic
can't be packaged honestly, say so now.

## The script

- **The hook** is done by second 15. The first part already pays off some of it, the rest goes deeper.
- **A new reason to stay every 60 to 90 seconds,** and at the start of each part: a question, a turn ("this is where it breaks"), a visible change.
- **What the viewer sees carries it.** Prefer a demo built for the video. Never one from the owner's job.
- **The end:** the decision, and when it would be the other way round. Then the end card.

**The shape follows the series** in config, and differs from the last video's:

| Kind | Parts |
|---|---|
| A failure | The setup, what came out, where it breaks, the cause in the design, the fix |
| A decision | The constraint, the options, what each costs, the choice and when it flips |
| A distinction | Two things people mix up, one test that separates them, an example of each, what changes |
| A live build | Only when the demo itself is the proof. Add coding prompts |

If the owner has a format of their own, use their words for it. Never invent one, and never bring back one they dropped.

```markdown
# [Working title]

**Series:** ...   **Track:** ...   **Length:** [n] min
**The owner's point:** [one line, and where it comes from]
**The promise:** title "...", thumbnail "...", opening "..."
**Different from the last five:** [one line]

## Hook options
1. ... 4. [chosen one marked]

## HOOK (0:00 to 0:15)
[VOICEOVER]: ...
[ON SCREEN]: ...

## [Part, named by what happens]
[VOICEOVER]: ...
[ON SCREEN]: ...

## TAKEAWAY
[VOICEOVER]: ...
[ON SCREEN]: end card
```

Each part of the voiceover can be recorded alone: no sentence runs over into the next part.

## Coding prompts

Only for a live build, in `drafts/coding-prompts.md`: the prompts to type while recording, in order, each with the part of the script it belongs to.
Write what a person would really type, not a polished version. What the tool answers is unknown until the owner has done the dry run:
`[NEEDS: output of the dry run]`.
