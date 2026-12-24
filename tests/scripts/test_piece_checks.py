#!/usr/bin/env python3
"""Tests for `piece`, `links` and `target` in scripts/validation/checks.py. Each case is a mistake that once got through.
Run with:  python3 tests/scripts/test_piece_checks.py      No network: pages are planted."""

import io
import json
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/validation"))
import checks  # noqa: E402

CONFIG = {"identity": {"disclaimer": "Opinions here are mine, not my employer's."},
          "channels": {"newsletter": {"subscribeUrl": "https://news.example.com/subscribe"}}}
FOOT = "\n\n*Opinions here are mine, not my employer's.*\n"
SUB = "\n\n[Subscribe](https://news.example.com/subscribe)"
SOURCE = "The tool looks at static constant references and nothing that happens while the program is running at all."

# name, channel, text, the author's words (None: not given), exit code, text the output must hold
PIECES = [
    ("X: over 280 after a guess", "x", "a" * 281, None, 1, "281 of 280"),
    ("X: exactly 280", "x", "a" * 280, None, 0, ""),
    ("X: a link counts as 23", "x", "a" * 256 + " https://example.com/" + "b" * 90, None, 0, ""),
    ("X: a short link also counts as 23", "x", "a" * 258 + " https://a.io", None, 1, "282 of 280"),
    ("X: an emoji counts as 2", "x", "a" * 279 + "\U0001F600", None, 1, "281 of 280"),
    ("X: only the post in the code block is measured", "x", "Notes " * 90 + "\n```\nShort post.\n```\n", None, 0, ""),
    ("X: the second block is measured too", "x", "```\nShort.\n```\n```\n" + "a" * 300 + "\n```\n", None, 1, "300 of 280"),
    ("X: an empty file is not a pass", "x", "\n", None, 2, "no text"),
    ("LinkedIn: footer added to a post", "linkedin", "One update writes five indexes." + FOOT, None, 1, "footer"),
    ("LinkedIn: reworded footer is found too", "linkedin", "One update.\n\nViews are my own and not those of my employer.", None, 1, "footer"),
    ("LinkedIn: clean", "linkedin", "One update writes five indexes.\n\nWhich would you drop?", None, 0, ""),
    ("LinkedIn: over 3,000", "linkedin", "One line.\n" + "a" * 3000, None, 1, "of 3000"),
    ("LinkedIn: long first line is a note", "linkedin", "a" * 150 + "\n\nMore.", None, 0, "first line"),
    ("Opinion: no saved line", "linkedin", "One update writes five indexes.\n\nI'd drop two of them.", None, 2, "I'd drop two"),
    ("Opinion: curly apostrophe", "linkedin", "One update.\n\nI\u2019d drop two of them.", None, 2, "drop two"),
    ("Opinion: saved line covers it", "linkedin", "One update.\n\nI'd drop two of the indexes.", "I would drop two indexes, unless reads need them.", 0, ""),
    ("Opinion: saved words are about something else", "linkedin", "One update.\n\nI'd drop two of the indexes.", "Kafka is fine for us.", 2, "drop two"),
    ("Newsletter: open marker stalls it", "newsletter", "Hello.\n\n[NEEDS: opinion, would you do it again?]" + FOOT, None, 2, "opinion, would you"),
    ("Empty markers in a table: one line each", "article", "| a | [NEEDS] | [NEEDS] |" + SUB + FOOT, None, 2, "line 1 waits for 2 empty"),
    ("Newsletter: no footer", "newsletter", "Hello.", None, 1, "footer"),
    ("Article: complete", "article", "# T\n\nText." + SUB + FOOT, None, 0, ""),
    ("Article: no footer", "article", "# T\n\nText." + SUB, None, 1, "footer"),
    ("Article: footer isn't last", "article", "# T\n\nText." + FOOT + SUB, None, 1, "footer"),
    ("Article: only the references come after the footer", "article", "# T\n\nText." + SUB + FOOT + "\n## References\n\n- A page\n\n- B", None, 0, ""),
    ("Article: no newsletter link", "article", "# T\n\nText." + FOOT, None, 1, "newsletter"),
    ("Article: over 3,000 words is a note", "article", "word " * 3001 + SUB + FOOT, None, 0, "3,0"),
    ("Video description: footer doesn't belong", "video", "What breaks." + FOOT, None, 1, "footer"),
    ("A voice block fails here too", "x", "A retry \u2014 or two.", None, 1, "P1"),
]
ROW = "| {} | {} | {} | {} | {} | {} | | |\n"
HEAD = "# Targets\n\n| Date | Piece | Platform | Metric | Target | Actual (7 days) | Met? | Lesson |\n|---|---|---|---|---|---|---|---|\n"


def run(args, **kw):
    out = io.StringIO()
    with redirect_stdout(out), redirect_stderr(out):
        rc = checks.main(args, **kw)
    return rc, out.getvalue()


def main():
    res = []
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "config.json").write_text(json.dumps(CONFIG)); (t / "terms.txt").write_text("Zorbcorp\n"); (t / "src.md").write_text(SOURCE)
        base = ["--config", str(t / "config.json"), "--terms", str(t / "terms.txt")]

        def piece(channel, text, *extra):
            (t / "p.md").write_text(text)
            return run(["piece", "--channel", channel, str(t / "p.md"), *base, *extra])
        for name, ch, text, words, want, has in PIECES:
            extra = []
            if words is not None:
                (t / "w.md").write_text(words); extra = ["--words", str(t / "w.md")]
            rc, out = piece(ch, text, *extra)
            res.append((f"{name}: want {want}, got {rc}: {out.strip()[:160]}", rc == want and has in out))
        src = ["--sources", str(t / "src.md")]
        rc, out = piece("linkedin", "It looks at static constant references and nothing that happens later.", *src)
        res.append(("eight words copied from a source", rc == 1 and "copied" in out))
        rc, _ = piece("linkedin", 'The docs say it "looks at static constant references and nothing that happens" later.', *src)
        res.append(("the same words in quotation marks", rc == 0))
        rc, _ = piece("linkedin", "It reads the code and never runs it.", *src)
        res.append(("own words", rc == 0))
        rc, out = piece("linkedin", "Zorbcorp did it.")
        res.append(("a private term fails here too", rc == 1 and "private term" in out))
        (t / "ok.md").write_text("Netflix kept user requests above 99.4% while 12x more pre-fetch requests arrived. Three checks, 1,200 rows. It fails first.")
        good = {"title": "Pre-fetch fails first", "size": "portrait", "columns": 2, "icons": True, "cards": [{"heading": "User requests", "lines": ["above 99.4%"], "icon": "gauge-99", "tone": "a"}]}
        alt = "Card with one panel showing user requests kept above 99.4 percent"

        def image(spec, alt_text=alt, name="i.card.json"):
            (t / name).write_text(spec if isinstance(spec, str) else json.dumps(spec))
            return run(["image", str(t / name), "--approved", str(t / "ok.md"), "--terms", str(t / "terms.txt"), *(["--alt", alt_text] if alt_text else [])])

        def card(line):
            return {**good, "cards": [{"heading": "User requests", "lines": [line]}]}
        svg = '<svg xmlns="http://www.w3.org/2000/svg" width="1600"><style>.a{font-size:77px}</style><text x="55">above <tspan>%s</tspan></text></svg>'
        for name, args, want, has in (("image: text matches", (good,), 0, ""), ("image: a wrong number", (card("above 99.9%"),), 1, "99.9"),
                                      ("image: a number with a comma", (card("1,200 rows"),), 0, ""), ("image: 3 for the word three", (card("3 checks"),), 0, ""),
                                      ("image: words that aren't in the text are a note", (card("Kubernetes saves everything"),), 0, "kubernetes"),
                                      ("image: no alt text", (good, None), 2, "alt"), ("image: alt text too short", (good, "a card"), 1, "alt"),
                                      ("image: a wrong number in the alt text", (good, "Card with one panel showing user requests kept above 98 percent"), 1, "98"),
                                      ("image: a dash", (card("user requests \u2014 above 99.4%"),), 1, "P1"), ("image: a private term", (card("Zorbcorp"),), 1, "private term"),
                                      ("svg: only its text counts, not sizes", (svg % "99.4%", alt, "i.svg"), 0, ""), ("svg: a wrong number", (svg % "99.5%", alt, "i.svg"), 1, "99.5"),
                                      ("image: broken file", ("{",), 2, "read"), ("image: no text in it", ("{}",), 2, "no text")):
            rc, out = image(*args)
            res.append((f"{name}: want {want}, got {rc}: {out[:200]}", rc == want and has in out))
        rc, _ = run(["piece", "--channel", "article", str(t / "src.md"), "--config", str(t / "none.json"), "--terms", str(t / "terms.txt")])
        res.append(("no config: footer could not be checked", rc == 2))

        pages = {"https://ok.example/a": (200, "fine"), "https://gone.example/b": (404, ""), "https://shy.example/c": (403, ""),
                 "https://arxiv.org/abs/1": (200, "Comments: This paper has been withdrawn by the authors"), "https://down.example/d": (None, "timeout"),
                 "https://blog.example/w": (200, "we have withdrawn support")}
        for urls, want in ((["https://ok.example/a"], 0), (["https://gone.example/b"], 1), (["https://shy.example/c"], 2), (["https://arxiv.org/abs/1"], 1),
                           (["https://arxiv.org/pdf/1"], 1), (["https://down.example/d"], 2), (["https://shy.example/c", "https://gone.example/b"], 1),
                           (["https://blog.example/w"], 0), ([], 0)):
            (t / "l.md").write_text("Text " + " ".join(f"[x]({u})" for u in urls))
            rc, out = run(["links", str(t / "l.md")], fetch=lambda u: pages[u])
            res.append((f"links {urls}: want {want}, got {rc}: {out[:120]}", rc == want))

        (t / "rules.md").write_text("## Other\n- https://fine.example/x\n\n## Blocked sources (never cite)\n- arXiv 2606.00001, \"A paper\": withdrawn. Use arXiv 2306.00002 instead.\n- https://bad.example/post\n\n## Next\n- arXiv 2606.00003\n")
        for name, text, want in (("a blocked paper as a link", "https://arxiv.org/abs/2606.00001v2", 1), ("a blocked paper only by its number", "as shown in arXiv 2606.00001", 1),
                                 ("a blocked page", "[x](https://bad.example/post/)", 1), ("the replacement named next to it", "https://arxiv.org/abs/2306.00002", 0), ("other sections don't block", "arXiv 2606.00003 and https://fine.example/x", 0)):
            (t / "b.md").write_text(text)
            rc, out = run(["links", str(t / "b.md"), "--blocked", str(t / "rules.md")], fetch=lambda u: (200, "fine"))
            res.append((f"blocked sources, {name}: want {want}, got {rc}: {out[:120]}", rc == want))

        def target(rows, *extra):
            (t / "targets.md").write_text(HEAD + "".join(ROW.format(*r) for r in rows))
            return run(["target", "--platform", "LinkedIn", "--metric", "impressions", "--file", str(t / "targets.md"), *extra])
        li = lambda d, a, piece="post": (f"2026-11-{d}", piece, "LinkedIn", "impressions", "300", a)
        rows = [li(10, "1,250 (day 7)"), li(11, "70"), li(12, "90 (read 1 Dec, day 8)"), li(13, "110"), li(14, "36"), li(15, "100"), li(16, "80")]
        rc, out = target(rows)
        res.append((f"median of the last 6, not the old best: {out[:200]}", rc == 0 and out.startswith("Target: 85") and "1250" not in out))
        rc, out = target(rows[:5])
        res.append((f"one viral post doesn't raise it: {out[:120]}", rc == 0 and out.startswith("Target: 90")))
        rc, out = target(rows + [li(17, "178 at 7 h (interim)"), li(18, ""), li(19, "173 at day 3"), li(20, "no 7 h read; 9 later")])
        res.append((f"early, missing and unread numbers don't count, and are named: {out[:300]}", rc == 0 and out.startswith("Target: 85") and "178" in out and "missing" in out))
        rc, out = target(rows[:3])
        res.append(("under 4 readings: first baseline, not a pass", rc == 2 and "first baseline" in out))
        rc, out = target(rows + [li(21 + i, "500", "a card") for i in range(4)], "--unlike", "card")
        res.append(("--unlike keeps to one kind", rc == 0 and out.startswith("Target: 85")))
        rc, out = target(rows + [li(21 + i, "500", "a card") for i in range(4)], "--like", "card")
        res.append(("--like keeps to one kind", rc == 0 and out.startswith("Target: 500")))
        noted = [(*r[:4], "300 (cards get less)", r[5]) for r in rows]
        rc, out = target(noted, "--unlike", "card")
        res.append(("the kind is read from the piece, not from the note next to the target", rc == 0 and out.startswith("Target: 85")))
        rc, _ = run(["target", "--platform", "X", "--metric", "views", "--file", str(t / "none.md")])
        res.append(("no targets file is not a pass", rc == 2))
    bad = [n for n, ok in res if not ok]
    for n in bad:
        print("FAILED:", n)
    print(f"{len(res) - len(bad)}/{len(res)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
