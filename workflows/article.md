# Article

**Read by:** the Lead only, after [common.md](common.md), which has the roles, the rules for every piece, the review loop and the filing.

| # | Step | Who | Result |
|---|---|---|---|
| 1 | Suggest 2 or 3 topics and recommend one, after `.venv/bin/python scripts/reporting/published_list.py`. **Stop: topic** | Script, then Scout | Topic |
| 2 | Research with sources, public examples and points where sources disagree | Researcher | `research/research-brief.md` |
| 3 | Check the sources, as for a post | Script, else Lead | Pass, fail or could not check |
| 4 | Ask for the owner's angle, unless `brief.md` covers it. **Stop: angle** | Lead | `brief.md` |
| 5 | Outline, then the review loop. **Stop: outline** | Writer, Reviewer | `plan.md` |
| 6 | Draft from the approved outline | Writer | `drafts/draft.md` |
| 7 | Diagrams where the structure needs one | Designer, Visual Reviewer | `artifacts/images/` |
| 8 | Review loop on the draft | Reviewer | Record |
| 9 | Hand over with the open markers as one list. **Stop: answers, edits, approval** | Lead | `artifacts/article.md` |
| 10 | Publishing file and the Medium copy; the social posts get their own review | Writer, Reviewer | `artifacts/seo-and-publish.md`, `artifacts/medium.html` |
| 11 | Hand over. **Stop: publish** | Lead | Message to the owner |
| 12 | Publish on the main blog, say "done" | **Owner** | Live address |
| 13 | Add the address to `published-posts.md`, plan the social posts, move the folder to `workspace/published/articles/` | Script, else Lead | Published folder |
| 14 | Two days later: the Dev.to and Medium copies go out; check both are live and link back to the original | Owner; Lead checks | Live copies |

**Step 10, once the owner calls the draft final:**
- Write every section before publishing. The live address is known in advance: the blog address in config plus the slug.
  After publishing, confirm that it matches.
- Build `medium.html` only now, never while the draft still changes. The previous one is in its own article's folder.
  What it holds is in the publishing guide of `blog-writer`.

**Step 14, why two days:** search engines should index the original first. Schedule both copies for publish day + 2. A
scheduled Dev.to post is in neither of its API lists, so a script can't see it until it is live; don't report it missing.

**The outline stop is temporary.** It goes away after three articles in a row where the owner changes nothing
important in the outline. The owner decides when that is reached. Shorter answers ("skip", "ok") count as approval.
