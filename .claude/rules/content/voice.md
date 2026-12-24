---
paths:
  - "workspace/active/**"
---

# Voice: how every piece sounds

**Read by:** whoever writes (the Writer, or the chat using a writing skill) and the Reviewer. One copy: a new voice rule
goes here, never into a skill or an agent file.

How to write, for posts, articles, newsletters and scripts. First lines and titles are in `openings.md`. What may be said
at all (content limits, honest claims, missing opinions) is in `.claude/rules/core.md`, which outranks this file.

## Who is speaking

The person in `identity.author` in `config.json`: first person, direct, one engineer talking to another. Never a brand,
a teacher or a salesperson.

The reader is `positioning.audienceSeniority`. Assume what that reader knows. Explaining the basics to them doesn't help;
it shows the writer misjudged them.

## Sentences

1. **Point first.** Say it, then support it. Never announce what is coming.
2. **Plain words.** The most exact word, not the most impressive. "Use", not "utilize".
3. **Uneven lengths.** Some sentences short. Others longer, with a clause that carries real weight. Paragraphs don't all
   end on a neat line.
4. **One idea per paragraph,** and each follows from the one before: setup, turn, consequence. Not a row of facts.
5. **Name the thing.** "The payment call", not "this" or "the system", when the reader could wonder which.
6. **No dashes.** No em-dash, no en-dash, no `--`. Use a comma, period, colon, semicolon or parentheses. A range such as
   10–20 is fine.
7. **No hype.** No exclamation marks for excitement, no sales words.

The blocked words and phrases are in `scripts/voice_rules.json`, and `scripts/validation/checks.py voice <file>` finds them. Don't
copy that list anywhere.

## Substance

1. **Every abstract point gets something concrete:** an example built for the piece, or a public case with its source.
   Label an invented example as one. When several terms are compared, each gets its own example.
2. **Same strength as the source.** "Up to" stays "up to", a plan stays a plan, and one team's result isn't a rule. Check
   every "most", "always", "never" and "can't" against the source, or soften it.
3. **Show the other side.** A choice comes with what it costs and when it would be wrong.
4. **Something worth remembering.** One exact phrase or number a reader could repeat tomorrow.
5. **Own words.** Rewrite quotes and close paraphrases fully, however short. For a neat summary line, search for its
   distinctive phrase; if a source already says it that way, write it again.

## What makes a text read as generated

It is the stacking that gives it away. Write the piece without these:

| Pattern | Instead |
|---|---|
| "Not X, but Y", against a view nobody holds | Say Y |
| Groups of three because three sounds good | As many as there are |
| A one-line dramatic closer, or a row of fragments | End on the consequence, the decision or the question |
| A saying that sounds deep | The specific claim behind it |
| A staged start ("Here's the thing") | Start with the thing |
| Arguing with nobody ("To be clear") | Cut it |
| Several sentences in a row that open the same way | Vary them, or join two |
| Big importance ("marks a turning point") | What changed, and for whom |
| "Linked to" or "tied to" with no mechanism | How one causes the other |
| A tail that explains nothing (", highlighting the need for...") | Cut it, or make it a sentence with a fact |
| Unnamed experts | The name and the link, or cut it |
| Bold on every list label, or a list where a sentence would do | Prose |
| Saying again what the reader already has | Cut it |

Never add an invented detail to sound human. If a detail is missing, the missing detail is the finding.

## Spoken text

For Shorts and videos, the same rules, and:

- Read it aloud. If a sentence needs a second breath, split it.
- Short sentences, one number at a time. Write numbers and terms the way they are said.
- The voice and the screen say the same thing; the screen never carries a claim the voice doesn't.

## Before handing it over

1. Run `scripts/validation/checks.py voice <file>` and fix every `BLOCK`.
2. Read the piece once as a stranger scrolling fast. Where would they stop, and why?
3. Read each paragraph's last line. If it only sounds good, cut it.
