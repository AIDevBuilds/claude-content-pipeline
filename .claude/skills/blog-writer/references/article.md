# Articles

Contents: the author's angle, titles, outline, draft, one section, ending.

## The author's angle (only in a chat; an agent gets it as a file)

The outline is built on what the author thinks, so ask first. Read `brief.md` in the article's folder; if it covers this
article, use it. Otherwise read the research brief, ask **one round of 3 to 5 numbered questions, and stop**:
- where the sources disagree: which side, and what would change their mind
- which common advice on this topic is wrong or incomplete
- what a reader should decide differently
- the one sentence they would defend in an argument
- a public repo or proof of concept of their own that bears on it

Facts you look up yourself. Where known positions exist, list them with who holds each, and never say which one to pick: a
suggested opinion comes back as theirs. Never ask about their job; offer a public case instead. A second round, 3 questions at
most, only if an answer opens a new choice. "Skip" is an answer.

Save every question and answer in the author's own words, with the date. If an answer draws on the job, leave that part out of
every file and note only that something was left out. Mark `[framing?]` if it goes past `honestFraming.useThis`, `[clear?]` if
it describes a technique that may be new, and use neither until it is settled.

## Titles

3 or 4 options in different patterns from `openings.md`. For each, one line: what the article must deliver to pay it off.
Recommend one.

## Outline

- Titles as above, one series from `series[]` (honour its description; if none fits, say so)
- 3 to 5 sections, each with a one-line claim, not a label
- The example the article hangs on
- Read time

**Working notes** go below that, for whoever writes the draft: per section the facts to use with their sources, and any table or
diagram. The author doesn't have to read them, and they don't count towards the length.

Keep the part above the notes short enough to approve in two minutes: under 700 words. **What waits for the author goes at the top.** Explain a
concept before a section uses it.

The thesis starts from the author's angle. Each "I would" or "my reading" traces to a line in the angle file; a skipped answer
stays `[NEEDS: ...]`. If a source contradicts the author, say so to them; bend neither.

**About 3,000 words, 12 minutes.** Longer: propose two articles, with the split point and what each one claims alone.

## Draft

- **Opening:** one specific case that proves the title, not a neighbouring one. By about word 150 the thesis is stated, with one
  honest line on why to trust it: the public sources read, or the author's own measured project.
- **Body:** the approved outline, in order. Each section moves the argument.
- **Examples:** code, a scenario built for the article and labelled as invented, or a public case with its source. Comparing
  terms: each gets its own example.
- **Conditions stay.** If a claim holds only while something is true, that condition is in the same paragraph.
- **Strong claims from the brief** ("the most common", "everyone", "always"): check the cited source. Not backed: soften or cut.
- **Diagrams:** name the places where a structure (layers, a comparison, a decision path) is clearer drawn. The images are made
  with `blog-images`.

Count the words without the sources. Over budget: say so, with the best split.

## One section

Only the section asked for, within 15% of its length. Pick up from the section before; don't introduce the article again.
End on the consequence, not on a slogan.

## Ending

1. A takeaway of one or two sentences: the decision, said plainly.
2. The newsletter block, if `channels.newsletter.subscribeUrl` is set. Rewrite the words for this article's topic; the link
   stays exactly as in config:

   > **Enjoyed this breakdown?** I write about <this article's topic> in my newsletter, **{channels.newsletter.name}**.
   >
   > [Subscribe here →]({channels.newsletter.subscribeUrl})

3. `identity.disclaimer`, if set, word for word, in italics, as the last line.
