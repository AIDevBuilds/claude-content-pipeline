#!/usr/bin/env python3
"""Code checks run before the Reviewer sees a piece.

    python3 scripts/validation/checks.py all workspace/active/article-x/drafts/draft.md          # both checks; what the review loops run
    python3 scripts/validation/checks.py limits workspace/active/article-x/drafts/draft.md workspace/active/short-x/drafts/x.script.md
    cat reply.txt | python3 scripts/validation/checks.py voice -
    python3 scripts/validation/checks.py piece --channel x post.md       # both checks, plus what this channel needs
    python3 scripts/validation/checks.py image x.card.json --approved post.md --alt "..."   # an image's text, before it is rendered
    python3 scripts/validation/checks.py links workspace/active/article-x/drafts/draft.md        # opens every link, and refuses blocked sources
    python3 scripts/validation/checks.py target --platform X --metric impressions

`limits` (G25): the content-limit scan. Every line of every file is matched against the
private terms list ("Words never in public files" in CLAUDE.local.md, the list pre-commit uses: employer,
client and other names that never appear in public text). Matching ignores case and,
for terms that start or end with a letter or digit, respects word edges, so a short term
doesn't fire inside a longer word. Exit 1 with one line per hit; exit 0 when clean.
The scan backs up the content-limit rules; it does not replace reading them.

Identity values from config.json are not scanned here: a post may name the newsletter or
link the blog. pre-commit still keeps those out of public repo files.

`voice`: words, phrases and dashes that read as generated, from scripts/voice_rules.json (the
copy-reviewer agent reads the same file). A BLOCK exits 1. A note never fails: the word may be right
where it stands, and the Reviewer decides. Links, inline code, HTML comments, front matter and code
blocks with a programming language are skipped; plain blocks are read, because post text is kept in them.

`piece`: `limits` and `voice`, then the measured length, open [NEEDS: ...] markers, the footer (closes articles and
newsletters, never on posts or video descriptions), the newsletter link in an article, opinions with no saved line from the
author (--words) and eight words in a row copied from a source (--sources). In a post file with plain code blocks, each block
is one post. `target`: the median of the last six 7-day results of the same kind, from workspace/tracking/targets.md.

`image`: every number in the image and its alt text must be in the approved text. Words that aren't there are a note.

`piece`, `image`, `links` and `target` exit 0 for pass, 1 for fail, 2 for could not check or still open. 2 is never a pass.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import statistics
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DENYLIST = REPO / "CLAUDE.local.md"
VOICE_RULES = REPO / "scripts" / "voice_rules.json"
PROSE_FENCES = {"", "text", "txt", "md", "markdown", "plain", "plaintext"}
GAP = r"(?:[^\S\n]+|[^\S\n]*\n[^\S\n]*)"  # a space, or one line break, never a new paragraph
SKIPPED = re.compile(r"(?s)\A---\n.*?\n---(?=\n)|<!--.*?-->|(?<=\])\([^()\n]*(?:\([^()\n]*\)[^()\n]*)*\)|<?\bhttps?://[^\s)>\]]+|"
                     r"(`+)(?!`)[^\n]*?(?<!`)\1(?!`)|</?[a-zA-Z][^<>\n]*>|(?<![\w/])[\w./-]*/[\w.-]+\.\w{2,4}\b")
DASH = re.compile(r"\u2014|(?<!\d)\u2013|\u2013(?!\d)|(?<=\w)--(?=\w)|(?<=\S) --(?=\s)")


def load_terms(path: Path) -> list[str]:
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".md":  # only the "- " lines of the word list
        part = re.search(r"(?ms)^## Words never in public files[^\n]*\n(.*?)(?=^## |\Z)", text)
        return [l[2:].strip() for l in part[1].splitlines() if l.startswith("- ")] if part else []
    return [l.strip() for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]


def pattern(term: str) -> re.Pattern:
    left = r"(?<![A-Za-z0-9])" if term[:1].isalnum() else ""
    right = r"(?![A-Za-z0-9])" if term[-1:].isalnum() else ""
    return re.compile(left + re.escape(term) + right, re.IGNORECASE)


def scan(text: str, terms: list[str]) -> list[tuple[int, str]]:
    pats = [(t, pattern(t)) for t in dict.fromkeys(terms)]
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        for term, pat in pats:
            if pat.search(line):
                hits.append((n, term))
    return hits


def prose(text: str) -> str:
    """The text with everything that is not copy blanked out. Same length, same lines."""
    def blank(s: str) -> str:
        return re.sub(r"[^\n]", "\0", s)
    out, fence, keep = [], None, True
    for line in text.replace("\u2019", "'").splitlines(keepends=True):
        m = re.match(r"\s*(`{3,}|~{3,})\s*([\w+-]*)", line)
        if fence is None and m:
            fence, keep = m[1], m[2].lower() in PROSE_FENCES
            out.append(blank(line))
        elif fence and re.match(rf"\s*{re.escape(fence[0])}{{{len(fence)},}}\s*$", line):
            fence, keep = None, True
            out.append(blank(line))
        else:
            out.append(line if keep else blank(line))
    return SKIPPED.sub(lambda m: blank(m[0]), "".join(out))


def voice(text: str, rules: list[dict]) -> list[dict]:
    """Every match: {line, id, name, level, found, why}, in reading order."""
    body, hits = prose(text), []
    starts = [0] + [m.end() for m in re.finditer(r"\n[^\S\n]*\n", body)]
    for r in rules:
        if r.get("builtin") == "dash":
            pat = DASH
        else:
            pat = re.compile(r"(?<![\w-])(?:" + "|".join(r["terms"]).replace(" ", GAP) + r")(?!\w)", re.IGNORECASE)
        found = list(pat.finditer(body))
        if r.get("min", 1) > 1:
            def group(m, whole=r.get("scope") == "piece"):
                return 0 if whole else sum(s <= m.start() for s in starts)
            count: dict = {}
            for m in found:
                count[group(m)] = count.get(group(m), 0) + 1
            found = [m for m in found if count[group(m)] >= r["min"]]
        for m in found:
            near = body[max(0, m.start() - 25):m.end() + 25].replace("\0", "")
            hits.append({"line": body.count("\n", 0, m.start()) + 1, "at": m.start(), "id": r["id"], "name": r["name"], "level": r["level"],
                         "found": " ".join(m[0].split()), "near": " ".join(near.split()), "why": r["why"]})
    return sorted(hits, key=lambda h: h["at"])


def run_voice(name: str, text: str, rules: list[dict]) -> int:
    """Prints the matches of one file; returns how many block."""
    hits, told = voice(text, rules), set()
    for h in hits:
        why = "" if h["id"] in told else f"  ({h['why']})"
        told.add(h["id"])
        label = "BLOCK" if h["level"] == "block" else "note "
        print(f"{name}:{h['line']}: {label} {h['id']} {h['name']} '{h['found']}' in \"{h['near']}\"{why}")
    return sum(h["level"] == "block" for h in hits)


LIMITS = {"x": 280, "linkedin": 3000}
FOOTED = ("article", "newsletter")
ANY_FOOTER = re.compile(r"(?:views|opinions)[^.\n]{0,40}\b(?:my own|mine)\b", re.IGNORECASE)
OPINION = re.compile(r"\bI(?:'d| would| prefer| recommend)\b|\bmy (?:pick|choice|rule|advice|preference|default)\b", re.IGNORECASE)
COMMON = set("i'd i would the a an of to in on it is are be and or if for my that this them they with than not do so as at by".split())
LINK = re.compile(r"https?://[^\s)>\]\"'`]+")


def words_of(text: str) -> list[str]:
    return re.findall(r"[\w'-]+", text.replace("\u2019", "'").lower())


def x_length(text: str) -> int:
    """X counts a link as 23, and an emoji or a CJK letter as 2."""
    text = LINK.sub("x" * 23, text)
    return sum(1 if ord(c) <= 4351 or 8192 <= ord(c) <= 8205 or 8208 <= ord(c) <= 8223 or 8242 <= ord(c) <= 8247 else 2 for c in text)


def posts_in(text: str) -> list[str]:
    """The text of each plain code block, or the whole file when there is none."""
    blocks = [m[2] for m in re.finditer(r"(?ms)^```([\w+-]*)[^\S\n]*\n(.*?)\n```[^\S\n]*$", text) if m[1].lower() in PROSE_FENCES]
    return [b.strip() for b in blocks or [text] if b.strip()]


def flat(text: str) -> str:
    return " ".join(re.sub(r"[*_>]", "", text.replace("\u2019", "'")).lower().split())


def shape(channel: str, text: str, config: dict | None, said: str | None, sources: list[str]) -> list[tuple[str, str]]:
    """What this channel needs: (level, message), where level is FAIL, OPEN or note."""
    out, posted = [], channel in LIMITS
    parts = posts_in(text) if posted else [text] if text.strip() else []
    if not parts:
        return [("OPEN", "no text to check")]
    body = "\n\n".join(parts)
    for n, part in enumerate(parts if posted else [], 1):
        size = x_length(part) if channel == "x" else len(part)
        if size > LIMITS[channel]:
            out.append(("FAIL", f"post {n} is {size} of {LIMITS[channel]} characters"))
    if channel == "linkedin" and len(first := parts[0].splitlines()[0]) > 140:
        out.append(("note", f"the first line is {len(first)} characters; about 140 show before the cut"))
    if channel == "article" and (count := len(re.findall(r"\b\w[\w'-]*", prose(text).replace("\0", " ")))) > 3000:
        out.append(("note", f"{count:,} words; over 3,000, consider two articles"))
    empty: dict[int, int] = {}
    for m in re.finditer(r"\[NEEDS:?\s*([^\]]*)\]?", text):
        line, waits = text.count("\n", 0, m.start()) + 1, " ".join(m[1].split())
        if waits:
            out.append(("OPEN", f"line {line} waits for: {waits[:120]}"))
        else:
            empty[line] = empty.get(line, 0) + 1
    out += [("OPEN", f"line {line} waits for {n} empty [NEEDS]") for line, n in empty.items()]

    footer = flat((config or {}).get("identity", {}).get("disclaimer") or "")
    if channel in FOOTED:
        if config is None:
            out.append(("OPEN", "footer and newsletter link: no config to compare with"))
        elif footer:
            main_text = re.split(r"(?mi)^#+ (?:references|sources)\b", text)[0]
            last = [p for p in re.split(r"\n\s*\n", main_text.strip()) if p.strip(" -*_\n")][-1:]
            if footer not in flat("".join(last)):
                out.append(("FAIL", "the footer (identity.disclaimer) isn't the last paragraph" if footer in flat(text) else "the footer (identity.disclaimer) is missing"))
    elif (footer and footer in flat(body)) or ANY_FOOTER.search(body):
        out.append(("FAIL", f"the footer doesn't belong on this channel ({channel})"))
    signup = ((config or {}).get("channels", {}).get("newsletter") or {}).get("subscribeUrl")
    if channel == "article" and signup and signup.rstrip("/") not in text:
        out.append(("FAIL", "the newsletter link (channels.newsletter.subscribeUrl) is missing"))

    known = set(words_of(said or "")) - COMMON
    for line in re.split(r"(?<=[.!?])\s+|\n+", prose(body).replace("\0", "")):
        if OPINION.search(line):
            own = set(words_of(line)) - COMMON
            if not own or len(own & known) < len(own) / 2:
                out.append(("OPEN", f"no saved line from the author for: \"{line.strip()[:120]}\""))
    if sources:
        size, seen = 8, set()
        for s in sources:
            w = words_of(s)
            seen |= {tuple(w[i:i + size]) for i in range(len(w) - size + 1)}
        for piece in re.split(r"[\"\u201c][^\"\u201c\u201d]*[\"\u201d]", prose(body).replace("\0", " ")):
            w, i = words_of(piece), 0
            while i <= len(w) - size:
                if tuple(w[i:i + size]) in seen:
                    out.append(("FAIL", f"copied from a source without quotation marks: \"{' '.join(w[i:i + size])}\""))
                    i += size
                else:
                    i += 1
    return out


LAYOUT = {"size", "columns", "tone", "kind", "icon", "id", "layout", "style", "theme", "dots", "snake", "numbers", "highlight", "video", "screenshot",
          "from", "to", "solid", "frame", "icons", "lead", "$schema"}
NUMBER_WORDS = dict(zip("one two three four five six seven eight nine ten eleven twelve".split(), map(str, range(1, 13))))


def image_text(name: str, raw: str) -> list[str]:
    """The words a reader sees: the <text> of an SVG, or a JSON spec without its layout settings."""
    if name.endswith(".svg"):
        return [html.unescape(re.sub(r"<[^>]+>", "", m)).strip() for m in re.findall(r"(?s)<text\b[^>]*>(.*?)</text>", raw)]

    def walk(node, key=""):
        if isinstance(node, dict):
            # a thumbnail's "highlight" is a part of its title, a flow's is true or false: neither adds words
            return [s for k, v in node.items() if k not in LAYOUT for s in ([k] if key == "labels" else walk(v, k))]
        if isinstance(node, list):
            return [s for v in node for s in walk(v, key)]
        return [str(node)] if isinstance(node, (str, int, float)) and not isinstance(node, bool) else []
    return walk(json.loads(raw))


def numbers_in(text: str) -> set[str]:
    found = {n.replace(",", "") for n in re.findall(r"\d+(?:[.,]\d+)*", text)}
    return found | {NUMBER_WORDS[w] for w in words_of(text) if w in NUMBER_WORDS}


def check_image(shown: list[str], approved: str, alt: str | None) -> list[tuple[str, str]]:
    if not any(s.strip() for s in shown):
        return [("OPEN", "no text found in the image file")]
    out, known, text = [], numbers_in(approved), " ".join(shown)
    for where, words in (("image", text), ("alt text", alt or "")):
        for n in sorted({x.replace(",", "") for x in re.findall(r"\d+(?:[.,]\d+)*", words)} - known):
            out.append(("FAIL", f"the number {n} in the {where} isn't in the approved text"))
    new = sorted({w for w in words_of(text) if len(w) > 3 and w[0].isalpha()} - set(words_of(approved)) - COMMON)
    if new:
        out.append(("note", f"not in the approved text: {', '.join(new[:25])}"))
    if alt is None:
        out.append(("OPEN", "no alt text given (--alt)"))
    elif len(alt.split()) < 8:
        out.append(("FAIL", f"the alt text has {len(alt.split())} words; 8 or more say what the image shows"))
    return out


def verdict(found: list[tuple[str, str]]) -> int:
    levels = {level for level, _ in found}
    return 1 if "FAIL" in levels else 2 if "OPEN" in levels else 0


PLAN_TABLES = {"Last month": ["Platform", "Planned and done", "Result", "Source", "Decision", "Why"],
               "Targets": ["Platform", "Metric", "Target", "From", "Look at it on", "If it is missed"],
               "Weekly mix": ["Kind", "A week", "Hours each", "Hours"], "Days": ["Date", "Kind", "What", "Status"],
               "Changes": ["Change", "Evidence", "Against it", "How we see that it worked"]}
NEEDS_YES = re.compile(r"\b(?:apply|applies|application|sign(?:s|ing)? up (?:for|to)|monetis\w*|monetiz\w*|sponsor\w*|affiliate|paid|sell\w*)\b", re.I)


def check_plan(text: str, hours: float) -> list[tuple[str, str]]:
    """A month plan: is it complete, do the hours add up, does every target come from past results."""
    out: list[tuple[str, str]] = []
    month = re.search(r"^# Month plan: (\d{4}-(?:0[1-9]|1[0-2]))\s*$", text, re.M)
    if not month:
        return [("FAIL", "the first line isn't '# Month plan: YYYY-MM'")]
    parts = {m[1].strip(): m[2] for m in re.finditer(r"^## ([^\n]+)\n(.*?)(?=^## |\Z)", text, re.M | re.S)}
    rows: dict[str, list[dict[str, str]]] = {}
    for name, heads in PLAN_TABLES.items():
        lines = [[c.strip() for c in re.split(r"(?<!\\)\|", l)[1:-1]] for l in parts.get(name, "").splitlines() if l.startswith("|")]
        if not lines or lines[0] != heads:
            out.append(("FAIL", f"no table '{name}' with the columns {', '.join(heads)}"))
            continue
        rows[name] = [dict(zip(heads, l)) for l in lines[1:] if not set("".join(l)) <= set("-: ")]
        out += [("FAIL", f"{name}: a row with {len(l)} of {len(heads)} cells: {' '.join(l)[:60]}") for l in lines[1:] if len(l) != len(heads)]
        if not rows[name] and name != "Changes":
            out.append(("FAIL", f"the table '{name}' is empty"))
    if "For the owner" not in parts:
        out.append(("FAIL", "no section 'For the owner'"))
    number = lambda s: float(m[0].replace(",", "")) if (m := re.match(r"\d[\d,]*(?:\.\d+)?", s)) else None

    said, sum_ = re.search(r"^Hours a week: ([\d.]+)", text, re.M), 0.0
    if not said or float(said[1]) != hours:
        out.append(("FAIL", f"'Hours a week' must be the owner's number, {hours:g}"))
    mix = {}
    for r in rows.get("Weekly mix", []):
        n, each, all_ = number(r["A week"]), number(r["Hours each"]), number(r["Hours"])
        if None in (n, each, all_):
            out.append(("FAIL", f"Weekly mix, {r['Kind']}: a number is missing"))
            continue
        mix[r["Kind"].lower()] = n
        sum_ += all_
        if abs(n * each - all_) > 0.05:
            out.append(("FAIL", f"Weekly mix, {r['Kind']}: {n:g} x {each:g} is {n * each:g}, not {all_:g}"))
    if sum_ > hours + 0.05:
        out.append(("FAIL", f"the week holds {sum_:g} hours, the owner has {hours:g}"))

    in_month = lambda s: re.match(r"\d{4}-\d\d-\d\d", s) and s.startswith(month[1]) and _is_day(s[:10])
    for r in rows.get("Targets", []):
        where, goal = f"Target {r['Platform']} {r['Metric']}", number(r["Target"])
        mid = re.search(r"median (\d[\d,]*(?:\.\d+)?) of (\d+)", r["From"])
        if goal is None and r["Target"].lower() != "first baseline":
            out.append(("FAIL", f"{where}: neither a number nor 'first baseline'"))
        elif goal is not None and not mid:
            out.append(("FAIL", f"{where}: {r['Target']} doesn't come from past results ('median <number> of <count>, <source>')"))
        elif goal is not None and int(mid[2]) < 4:
            out.append(("FAIL", f"{where}: only {mid[2]} results, that is 'first baseline'"))
        elif goal is not None and goal > 1.5 * number(mid[1]):
            out.append(("OPEN", f"{where}: {goal:g} is {goal / number(mid[1]):.1f} times the median, does the owner want that?" if number(mid[1]) else f"{where}: the median is 0"))
        if not in_month(r["Look at it on"]):
            out.append(("FAIL", f"{where}: 'Look at it on' isn't a day in {month[1]}"))

    weeks: dict[tuple, int] = {}
    for r in rows.get("Days", []):
        if not in_month(r["Date"]):
            out.append(("FAIL", f"Days: {r['Date']} isn't a day in {month[1]}"))
            continue
        kind, day = r["Kind"].lower(), dt.date.fromisoformat(r["Date"][:10])
        if kind not in mix:
            out.append(("FAIL", f"Days: {r['Date']} has '{r['Kind']}', which isn't in the weekly mix"))
        weeks[day.isocalendar()[:2] + (kind,)] = weeks.get(day.isocalendar()[:2] + (kind,), 0) + 1
    out += [("FAIL", f"Days: week {w} has {n} times '{k}', the mix says {mix[k]:g}") for (_, w, k), n in weeks.items() if k in mix and n > max(1, mix[k])]
    if len(rows.get("Changes", [])) > 2:
        out.append(("FAIL", f"{len(rows['Changes'])} changes in one month, 2 at most"))
    for name in ("Weekly mix", "Days", "Changes"):
        out += [("OPEN", f"{name}: '{m[0]}' may need a permission first: {l.strip()[:80]}") for l in parts.get(name, "").splitlines() if (m := NEEDS_YES.search(l))]
    out += [("OPEN", f"waits for: {m[1].strip()[:100]}") for m in re.finditer(r"\[NEEDS:?([^\]]*)\]", text)]
    return out


def _is_day(s: str) -> bool:
    try:
        return bool(dt.date.fromisoformat(s))
    except ValueError:
        return False


def fetch_page(url: str) -> tuple[int | None, str]:
    """(status, start of the page), or (None, reason) when there was no answer."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (link check)"}), timeout=15) as r:
            return r.status, r.read(300_000).decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except (OSError, ValueError) as e:
        return None, str(e)[:80]


def check_link(url: str, fetch) -> tuple[str, str] | None:
    paper = re.match(r"https?://(?:www\.)?arxiv\.org/(?:abs|pdf|html)/([\w./-]+?)(?:\.pdf)?$", url)
    status, page = fetch(f"https://arxiv.org/abs/{paper[1]}" if paper else url)
    if status in (404, 410):
        return "FAIL", f"{url}: page not found ({status})"
    if paper and re.search(r"(?:paper|submission|article|manuscript) (?:has been |is |was )?withdrawn|withdrawn by", page, re.IGNORECASE):
        return "FAIL", f"{url}: this paper was withdrawn"
    if status is None or status >= 400:
        return "OPEN", f"{url}: could not check ({status or page})"
    return None


def blocked_sources(path: Path) -> list[str]:
    """The first arXiv number or address of each item under "## Blocked sources". Later ones in an item are what to use instead."""
    part = re.search(r"(?ms)^## Blocked sources[^\n]*\n(.*?)(?=^## |\Z)", path.read_text(encoding="utf-8")) if path.is_file() else None
    items = re.split(r"(?m)^- ", part[1])[1:] if part else []
    return [m[0].rstrip("/.,") for i in items if (m := re.search(r"\b\d{4}\.\d{4,5}\b|https?://[^\s)>,]+", i))]


def target_rows(text: str) -> list[dict]:
    """The rows of targets.md. `value` is None when the 7-day result is missing or was read too early; `actual` says which."""
    rows = []
    for line in text.splitlines():
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]
        if len(cells) < 6 or not re.match(r"\d{4}-\d\d-\d\d", cells[0]):
            continue
        actual = cells[5]
        number, day = re.match(r"\d[\d,]*(?:\.\d+)?", actual), re.search(r"\bday (\d+)", actual)
        early = (day and int(day[1]) < 6) or re.search(r"interim|^\S+ at (?:about )?\d+(?: to \d+)? ?h\b", actual)
        rows.append({"date": cells[0][:10], "when": cells[0], "piece": cells[1], "platform": cells[2], "metric": cells[3], "actual": actual,
                     "kind": " ".join([cells[1], *cells[5:]]), "early": bool(number and early),
                     "value": float(number[0].replace(",", "")) if number and not early else None})
    return rows


def seven_day_target(text: str, platform: str, metric: str, like: str | None, unlike: str | None) -> tuple[int, str]:
    used, skipped = [], []
    for r in target_rows(text):
        if r["platform"].lower() != platform.lower() or r["metric"].lower() != metric.lower():
            continue
        if (like and not re.search(like, r["kind"], re.IGNORECASE)) or (unlike and re.search(unlike, r["kind"], re.IGNORECASE)):
            continue
        if r["value"] is None:
            skipped.append(f"  not used: {r['date']} {r['piece'][:60]}: {'too early, ' + r['actual'][:40] if r['early'] else 'result missing'}")
        else:
            used.append((r["date"], r["value"], r["piece"][:60]))
    used = sorted(used, key=lambda r: r[0])[-6:]
    lines = [f"  {v:g}  {d}  {p}" for d, v, p in used] + skipped
    if len(used) < 4:
        return 2, "\n".join([f"Target: first baseline. Only {len(used)} result(s) at 7 days; 4 are needed.", *lines])
    return 0, "\n".join([f"Target: {statistics.median(v for _, v, _ in used):g} {metric}, the median of the last {len(used)} on {platform}", *lines])


def main(argv: list[str] | None = None, fetch=fetch_page) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    lim = sub.add_parser("limits", help="scan files against the private terms list (G25)")
    lim.add_argument("files", nargs="+", help="files to scan; - reads stdin")
    lim.add_argument("--terms", type=Path, default=DENYLIST, help=argparse.SUPPRESS)
    voi = sub.add_parser("voice", help="find words, phrases and dashes that read as generated")
    voi.add_argument("files", nargs="+", help="files to check; - reads stdin")
    both = sub.add_parser("all", help="limits and voice; run this before the Reviewer")
    both.add_argument("files", nargs="+", help="files to check; - reads stdin")
    both.add_argument("--terms", type=Path, default=DENYLIST, help=argparse.SUPPRESS)
    pie = sub.add_parser("piece", help="limits, voice and what one channel needs")
    pie.add_argument("files", nargs="+", help="files to check; - reads stdin")
    pie.add_argument("--channel", required=True, choices=[*LIMITS, *FOOTED, "video"], help="video: a video or Short description")
    pie.add_argument("--words", type=Path, help="file with the author's own words on this piece")
    pie.add_argument("--sources", type=Path, nargs="+", default=[], help="files the piece must not copy from")
    pie.add_argument("--config", type=Path, default=REPO / "config.json", help=argparse.SUPPRESS)
    pie.add_argument("--terms", type=Path, default=DENYLIST, help=argparse.SUPPRESS)
    img = sub.add_parser("image", help="an image's text against the approved text")
    img.add_argument("files", nargs=1, help="the .json spec or the .svg")
    img.add_argument("--approved", type=Path, nargs="+", required=True, help="files with the approved text")
    img.add_argument("--alt", help="the alt text")
    img.add_argument("--terms", type=Path, default=DENYLIST, help=argparse.SUPPRESS)
    lnk = sub.add_parser("links", help="open every link in the files")
    lnk.add_argument("files", nargs="+", help="files to check; - reads stdin")
    lnk.add_argument("--blocked", type=Path, default=REPO / "knowledge" / "preferences" / "profile.md",
                     help="file with a \"## Blocked sources\" list; the first paper or address of each item is blocked")
    tar = sub.add_parser("target", help="7-day target from past results")
    tar.add_argument("--platform", required=True)
    tar.add_argument("--metric", required=True)
    tar.add_argument("--like", help="only rows that match this pattern, e.g. card")
    tar.add_argument("--unlike", help="leave out rows that match this pattern")
    tar.add_argument("--file", type=Path, default=REPO / "workspace" / "tracking" / "targets.md")
    pla = sub.add_parser("plan", help="a month plan: complete, hours add up, targets from past results")
    pla.add_argument("files", nargs=1, help="the plan file")
    pla.add_argument("--hours", type=float, required=True, help="hours a week the owner has")
    a = ap.parse_args(argv)

    if a.cmd == "target":
        if not a.file.is_file():
            print(f"could not check: no file at {a.file}")
            return 2
        code, said = seven_day_target(a.file.read_text(encoding="utf-8"), a.platform, a.metric, a.like, a.unlike)
        print(said)
        return code

    texts = [(f, sys.stdin.read() if f == "-" else Path(f).read_text(encoding="utf-8", errors="ignore")) for f in a.files]
    if a.cmd == "plan":
        found = check_plan(texts[0][1], a.hours)
        for level, message in found:
            print(f"{level} {message}")
        print(f"month plan: {sum(l == 'FAIL' for l, _ in found)} to fix, {sum(l == 'OPEN' for l, _ in found)} for the owner")
        return verdict(found)
    if a.cmd == "links":
        urls = list(dict.fromkeys(u.rstrip(".,;:") for _, text in texts for u in LINK.findall(text)))
        with ThreadPoolExecutor(8) as pool:
            found = [r for r in pool.map(lambda u: check_link(u, fetch), urls) if r]
        found += [("FAIL", f"blocked source: {s}") for s in blocked_sources(a.blocked) if any(s in text for _, text in texts)]
        for level, message in found:
            print(f"{level} {message}")
        print(f"{len(urls)} link(s), {len(found)} to look at")
        return verdict(found)

    if a.cmd == "image":
        try:
            shown = image_text(*texts[0])
        except ValueError as e:
            print(f"{a.files[0]}: OPEN can't read this file: {e}")
            return 2
        texts = [(a.files[0], "\n\n".join([*shown, a.alt or ""]))]

    failed = run_limits(texts, a.terms) if a.cmd in ("limits", "all", "piece", "image") else 0
    if a.cmd in ("voice", "all", "piece", "image"):
        rules = json.loads(VOICE_RULES.read_text(encoding="utf-8"))["rules"]
        blocked = sum(run_voice(f, text, rules) for f, text in texts)
        if blocked:
            print(f"{blocked} voice hit(s) to fix before review. A dash or word inside an exact quote or a title stays; say so.",
                  file=sys.stderr)
            failed = 1
    if a.cmd == "image":
        found = check_image(shown, "\n".join(f.read_text(encoding="utf-8", errors="ignore") for f in a.approved), a.alt)
        for level, message in found:
            print(f"{a.files[0]}: {level} {message}")
        failed = failed or verdict(found)
    if a.cmd == "piece":
        config = json.loads(a.config.read_text(encoding="utf-8")) if a.config.is_file() else None
        said = a.words.read_text(encoding="utf-8") if a.words else None
        found = []
        for f, text in texts:
            new = shape(a.channel, text, config, said, [s.read_text(encoding="utf-8", errors="ignore") for s in a.sources])
            for level, message in new:
                print(f"{f}: {level} {message}")
            found += new
        failed = failed or verdict(found)
    return failed


def run_limits(texts: list[tuple[str, str]], path: Path) -> int:
    terms = load_terms(path)
    if not terms:
        print(f"warning: no terms list at {path}; nothing to scan against", file=sys.stderr)
        return 0
    found = 0
    for f, text in texts:
        for n, term in scan(text, terms):
            shown = term if len(term) <= 40 else term[:37] + "..."
            print(f"{f}:{n}: contains a private term ('{shown}'); content limits (G25)")
            found += 1
    if found:
        print(f"{found} hit(s): remove them before review; do not reword around a limit.", file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
