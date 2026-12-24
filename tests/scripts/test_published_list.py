#!/usr/bin/env python3
"""Tests for scripts/reporting/published_list.py. No network: every source is planted. Run: python3 tests/scripts/test_published_list.py"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/reporting"))
import published_list as pl  # noqa: E402

CONFIG = {"channels": {"blog": {"rssUrl": "https://b.example/rss"}, "medium": {"rssUrl": "https://m.example/feed"},
                       "youtube": {"channelUrl": "https://www.youtube.com/@x"}}, "output": {"contentDir": "workspace"}}
RSS = """<?xml version="1.0"?><rss><channel>%s</channel></rss>"""
ITEM = "<item><title><![CDATA[%s]]></title><link>%s</link><pubDate>%s</pubDate></item>"
BLOG = RSS % (ITEM % ("Old | post", "https://b.example/old", "Mon, 05 Oct 2026 10:00:00 GMT") + ITEM % ("New post: why it isn't like the old one", "https://b.example/new", "Wed, 09 Dec 2026 10:00:00 GMT"))
MEDIUM = RSS % (ITEM % ("New Post: Why It Isn’t Like the Old One, Explained", "https://m.example/new?source=rss", "Thu, 10 Dec 2026 10:00:00 GMT") + ITEM % ("Only here", "https://m.example/only", "Thu, 11 Jun 2026 10:00:00 GMT"))


def main():
    res = []
    with tempfile.TemporaryDirectory() as t:
        r = Path(t); (r / "workspace/tracking").mkdir(parents=True); (r / "config.json").write_text(json.dumps(CONFIG))
        for d, text in (("2026-12-07-a", "First line here.\n\nMore."), ("2026-12-01-b", "An older one.")):
            (r / "posts/x" / d).mkdir(parents=True); (r / "posts/x" / d / "a.txt").write_text(text)
        (r / "posts/x/2026-12-08-c/artifacts").mkdir(parents=True); (r / "posts/x/2026-12-08-c/artifacts/posted.md").write_text("Posted words.\n"); (r / "posts/x/2026-12-08-c/post.md").write_text("Draft words.\n")
        (r / "posts/x/2026-12-09-d").mkdir(); (r / "posts/x/2026-12-09-d/post.md").write_text("Never posted.\n")
        ok_feed = lambda u: BLOG if "b.example" in u else MEDIUM
        ok_tube = lambda u: [{"title": "A Short", "id": "s1"}] if u.endswith("/shorts") else [{"title": "A video", "id": "v1"}]

        def go(feed=ok_feed, tube=ok_tube, day="2026-12-24"):
            rc = pl.main(["--posts", str(r / "posts/x")], root=r, feed=feed, tube=tube, today=day)
            return rc, (r / "workspace/tracking/published-list.md").read_text()
        rc, s = go()
        res += [("all sources: exit 0", rc == 0), ("newest first", s.index("New post") < s.index("Old \\| post")), ("a pipe in a title is escaped", "Old \\| post" in s),
                ("dates are ISO", "| 2026-12-09 | New post: why it isn't like the old one | https://b.example/new |" in s), ("Medium lists only what the blog doesn't have", "Only here" in s and "m.example/new" not in s),
                ("videos and Shorts", "https://youtu.be/v1" in s and "https://youtu.be/s1" in s), ("posts by first line", "| 2026-12-07 | First line here. |" in s),
                ("the posted text, not the draft", "Posted words." in s and "Draft words." not in s), ("a post that never went out isn't listed", "Never posted" not in s)]

        def dead(_):
            raise OSError("HTTP 403")
        rc, s = go(feed=dead, day="2026-12-31")
        res += [("a source that fails: exit 2, not a pass", rc == 2), ("its last known rows stay, with their date", "New post" in s and "could not check on 2026-12-31" in s and "from 2026-12-24" in s)]
        rc, s = go(feed=dead, day="2027-01-02")
        res.append(("failing twice keeps the first date", "New post" in s and "from 2026-12-24" in s and s.count("could not check") == 2))
        rc, s = go(tube=lambda u: [])
        res.append(("an empty answer isn't 'nothing published'", rc == 2 and "A Short" in s and "could not check" in s))
        (r / "workspace/tracking/published-list.md").unlink(); rc, s = go(feed=dead)
        res.append(("no old rows: says could not check, never 'none'", rc == 2 and "could not check" in s and "New post" not in s))
        (r / "config.json").write_text(json.dumps({"channels": {"blog": CONFIG["channels"]["blog"]}, "output": {"contentDir": "workspace"}})); rc, s = go()
        res.append(("a channel that isn't in config is left out", rc == 0 and "YouTube" not in s and "Medium" not in s))
        (r / "config.json").write_text(json.dumps({"channels": {"blog": {"rssUrl": "file:///etc/passwd"}}})); rc, s = go()
        res.append(("only web addresses are opened", rc == 2 and "not a web address" in s))
    for n, ok in res:
        if not ok:
            print("FAILED:", n)
    print(f"{sum(bool(o) for _, o in res)}/{len(res)} passed")
    return not all(o for _, o in res)


if __name__ == "__main__":
    sys.exit(main())
