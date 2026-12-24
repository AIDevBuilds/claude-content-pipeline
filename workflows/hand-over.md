# Hand-over format

**Read by:** the Lead only, which is the chat or the runner.

One format for every finished piece shown to the owner, in the chat and from automatic runs.
The playbook of the piece says when to hand over; this file says how. The aim: the owner can decide from the message alone,
without opening a file.

## The message, in this order

| # | Part | What it holds |
|---|---|---|
| 1 | **First line** | What waits for the owner, all of it: "Waiting for you: one question and the card choice." If nothing waits except posting, say that |
| 2 | **The piece** | In a code block, in short paragraphs, ready to paste. An article or newsletter: the file link and a three-line summary instead |
| 3 | **Image** | The image's path, then its alt text in its own code block. No card: one line saying why |
| 4 | **Open questions** | The list from the section below |
| 5 | **Decisions** | Each with the choices, what each one costs, and a pick |
| 6 | **Sources** | Each key fact: the owner's own work or found, with its link. Then what to read before defending it in comments |
| 7 | **Rating and place** | A score out of 10, why, and what would raise it. The series. Review rounds, and anything the reviewer still objects to |
| 8 | **Limits** | Anything close to a content limit, or a technique that may be new. Otherwise "nothing flagged" |
| 9 | **Target (7 days)** | One number, and the past pieces it comes from. No history: "first baseline" |
| 10 | **Check before you approve** | The one claim most likely to be wrong, and where to check it. Two or three for an article, newsletter or video |

**For an X or LinkedIn post,** parts 6 to 10 are one line each. **Skip parts 4 and 5 when they are empty;**
every other part is always there, so a missing one is a mistake and not a "none".

## Rules

- **Name only real decisions:** a choice of the owner's, an approval, spending, or something only they can access.
  Never invent one to seem thorough. Older ones still open are listed again.
- **One word is enough to answer.** If a decision needs a file to understand it, explain it better.
- **Never claim more than happened.** Say "ready to post", never "posted" or "sent"; only the owner's "done" makes it
  so. If a review stopped at its last round without a PASS, the first line says so.
- **Plain words.** No ids, commit numbers or step names unless the owner needs them to act.
- **Date it** when the message is saved to a file, because links and versions can change before it is read.

## Open questions

Every `[NEEDS: ...]` marker goes through this before anyone asks the owner anything.

**1. Sort each marker.**

| Kind | Examples | What happens |
|---|---|---|
| Look up | A version, date, public number, link or definition | Research it and add the source. The owner never sees it as a question. Not found: it becomes a cut |
| Ask | The owner's opinion, a choice, a result they measured, a detail of their own side project | Goes on the list |
| Cut | The text works without it, or the source can't be found | Remove the sentence and say so in the hand-over |
| Never ask | Anything from the owner's job: an incident, team, client, system or number | Look for a public example instead, and tell the owner. None found: cut the sentence. Never ask for a work example |

**2. Write the list.** At most 7, the most important first. More than 7: ask the first 7 and cut or look up the rest.

- One thing per question. No double questions.
- Quote the sentence the answer completes.
- Say **what happens without an answer**: the sentence is cut, or it is written without the opinion.
- For a choice, give a pick. **For an opinion, never suggest one:** a suggested opinion comes back as the owner's.
  Known positions may be listed with who holds each.

**3. Set a date.** Post: the day it is due. Article: the day before its publishing slot. Newsletter: two days before
sending. When it passes, ask once: "go without these, or move the day?" Silence is not a yes.

**4. Use the answers.** Save them in the owner's own words. The changed lines go back through the reviewer, for accuracy
and framing. If an answer mentions the owner's job or claims more than `honestFraming.useThis` allows, say so and
leave it out. "Default" means: do what the list said happens without an answer.

A piece is ready to publish only when no marker is left in it.

## Example

The post is invented, to show the shape.

> **Waiting for you: one question and the card choice.**
>
> ```
> You add a second region to survive an outage.
>
> Now every write waits for the other region, or risks being lost.
>
> [NEEDS: which one the owner would accept, and when]
> ```
>
> No image yet, see the choice below.
>
> **Question, needed today**
> 1. Which would you accept, slower writes or a small loss, and when? It completes the last line.
>    Without an answer, the post ends on the question to the reader.
>
> **Decision**
> - Card or text only? A card shows both options side by side, and needs one more review.
>   Text only is ready now. **My pick: text only,** the contrast is already clear in two lines.
>
> **Sources:** found, the database's replication docs (link). Read the part on commit modes before replying to comments.
> **Rating:** 7/10, a clear choice; your own view would make it an 8. Series: The Tradeoff. One review round, passed.
> **Limits:** nothing flagged.
> **Target (7 days):** 8 views, the median of your last 5 X posts.
> **Check before you approve:** "every write waits" is true only for synchronous replication. See the same docs page.
