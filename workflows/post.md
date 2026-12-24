# X post or LinkedIn post

**Read by:** the Lead only, after [common.md](common.md), which has the roles, the rules for every piece, the review loop and the filing.

**A scheduled post from an article** was already reviewed with the article. Go to step 7; don't review it again.

| # | Step | Who | Result |
|---|---|---|---|
| 1 | Pick one idea (see "Picking the idea") | Lead | Idea and its sources |
| 2 | Check the sources: links open and no paper was withdrawn (`python3 scripts/validation/checks.py links <file>`), none is on the blocked list, no other creator's post as the basis | Script, else Lead | Pass, fail or could not check |
| 3 | Write the post. The note's point 3 says: LinkedIn is text by default, X gets a card only if the point is visual. The Writer says whether this one needs a card, and why | Writer | Text |
| 4 | Make the card and its alt text, only if step 3 said yes. Before it is rendered: `python3 scripts/validation/checks.py image <file> --approved <post> --alt "<text>"` | Designer, then script | Image |
| 5 | Review loop for the text; Visual Reviewer for the card | Reviewers | Verdict and record |
| 6 | Set the 7-day target: `python3 scripts/validation/checks.py target --platform <name> --metric <name>`, with `--like` or `--unlike` to keep to one kind (a card, a text post) | Script | Number, or "first baseline" |
| 7 | **Hand over. Stop.** | Lead | Message to the owner |
| 8 | Post it, say "done" | **Owner** | |
| 9 | File it (see "After the owner says done" in `common.md`) | Script, else Lead | Records |

**Picking the idea,** in this order:
1. Not used on this platform yet, and not close to the last few posts.
2. Fits the open slot in the approved month plan (`python3 scripts/pipeline/approve.py plan` names the file; none: the owner's last mix), then the topic ratio (`positioning.contentMix`).
3. At most 2 of the last 10 posts on one component (a database, a queue, a cache). Count them; don't guess.
4. The owner's own ideas before ideas found elsewhere, then the oldest.
5. In an automatic run, not one that needs an opinion nobody has saved.

If an idea is skipped, say which one and why.

If the owner rejects the post, the idea goes back to unused and the Lead offers the next one.
LinkedIn only: about an hour after "done", remind the owner once to check comments.
