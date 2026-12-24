# The publishing file and the Medium copy

Write `seo-and-publish.md` in the article's `artifacts/` once the owner calls the draft final. First check that every image exists and is
used in the draft, and that the newsletter block and the disclaimer are there. If one is missing, say so and stop.

**Every section is written, or says why it is skipped.** Skip a platform whose address is empty in config.

## Main blog (`channels.blog`), the original

- Display title: 60 characters or fewer, 140 at most
- Slug: lowercase with hyphens. The live address is the blog address plus the slug, so later sections can use it now
- SEO title: 60 or fewer. SEO description: 150 or fewer
- Tags, lowercase
- Opening record: the pattern used for the title, the first X post and the LinkedIn first line, so results can be compared later

Measure every length and write it down.

## Copies, two days later

Both link back to the original as the canonical address.
- **Dev.to:** title, at most 4 tags, lowercase, no spaces.
- **Medium:** title, subtitle, at most 5 tags. Its policy wants AI help disclosed: one plain sentence in the first two paragraphs,
  **in the author's words** (`[NEEDS: ...]` until given). Not behind the paywall if the text is mostly generated.

## Social posts

List them with their day. Each is written in its own step with its own guide: X launch and drip, LinkedIn launch and two
follow-ups, communities.

## A card for the feed

Only if the article has a list of 4 to 8 parallel items, and never more than about one card post a week. The title is a claim, the
card shows what each item is, and the how stays in the article. Every word comes from the article with its qualifiers. Note the
post that carries it, the spec and image paths, and the alt text. Made with `blog-images`.

## Checklist at the end of the file

- [ ] Canonical address set on Dev.to and Medium
- [ ] Disclaimer on every copy of the article
- [ ] Content-limit flags cleared by the author
- [ ] Newsletter link in place
- [ ] X launch out, link in the reply; drip scheduled
- [ ] LinkedIn post out; follow-ups scheduled
- [ ] Community posts, after reading each one's rules
- [ ] Images uploaded again where a platform doesn't fetch them

## `medium.html`

Built only from the final draft, because Medium takes no markdown. In this order:
1. A blue box on how to paste it, for the owner
2. The article with real links, and the AI disclosure in its first two paragraphs
3. The numbered sources as links, the newsletter line, the disclaimer
4. A yellow box at each place an image must be uploaded, naming the file
