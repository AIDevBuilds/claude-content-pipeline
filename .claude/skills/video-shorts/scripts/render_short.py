#!/usr/bin/env python3
"""Render a branded vertical Short from a voiceover and a spec.

    .venv/bin/python .claude/skills/video-shorts/scripts/render_short.py video-data/shorts/<NN>-<slug>/<slug>.json

Spec (JSON):
    eyebrow       series name shown in the top band, e.g. "What AI Gets Wrong"
    title         first title line
    title_accent  second title line, drawn in the accent colour
    audio         voiceover mp3, path relative to the repo root
    text          the exact text the voiceover speaks
    out           output mp4, relative to the repo root (default: next to the spec, <slug>.mp4)
    timings       optional: JSON list of {"text","start","end"} word timings from a
                  transcription; without it, timings are estimated from the text
    look          optional outer frame: a preset name from assets/looks.json, or
                  {"preset": name, ...overrides}; without it the original light framed style
    duration      seconds, only for a spec without audio (a silent sample)

Options:
    --still 0,2.5   render PNG frames at these seconds instead of the video
                    (<slug>-f<sec>.png next to the spec); use it to check frame 0
    --no-lint       skip the layout check (only for Shorts made before it existed)
    --props         write the props file, print its path and the public folder, render nothing (check_short.py)

Brand colours come from brand.diagram.light in config.json, the brand name from
identity.brandName and the URL from channels.blog.url, so re-branding never touches
the template.

Nothing is written inside the skill folder. Render scratch (a copy of the voiceover,
the fonts, the props file) goes to <output.videoDir>/.cache/shorts/, which is safe to
delete; Remotion reads it through --public-dir.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
REPO = SKILL.parents[2]
MAX_WORDS = 4          # words per caption card
PAUSE_COMMA = 0.18     # seconds of silence assumed after , ; :
PAUSE_STOP = 0.38      # after . ! ?
LEAD_IN = 0.08


def duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


def playwright_shell() -> str | None:
    """Prefer the Chromium headless shell that ./setup.sh installs for Playwright.

    Remotion's own downloaded shell crashed on launch on macOS (icudtl.dat lookup)
    when run from a sandboxed shell; Playwright's build renders the same output.
    Falls back to Remotion's browser when Playwright's is not installed.
    """
    caches = [Path.home() / "Library/Caches/ms-playwright", Path.home() / ".cache/ms-playwright"]
    for cache in caches:
        hits = sorted(cache.glob("chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell"))
        if hits:
            return str(hits[-1])
    return None


def estimate_words(text: str, total: float) -> list[dict]:
    """Spread words across the audio by character weight, with pauses at punctuation."""
    words = text.split()
    pauses = [PAUSE_STOP if re.search(r"[.!?]$", w) else PAUSE_COMMA if re.search(r"[,;:]$", w) else 0
              for w in words]
    weights = [len(re.sub(r"\W", "", w)) + 2 for w in words]
    speak_time = total - LEAD_IN - sum(pauses[:-1])
    per_unit = speak_time / sum(weights)
    t, out = LEAD_IN, []
    for w, wt, p in zip(words, weights, pauses):
        end = t + wt * per_unit
        out.append({"text": w, "start": round(t, 3), "end": round(end, 3)})
        t = end + p
    return out


# Words a caption card should never end on: articles, prepositions, auxiliaries.
WEAK_END = {"a", "an", "the", "of", "to", "from", "in", "on", "at", "for", "with", "and",
            "or", "but", "it", "its", "is", "are", "was", "were", "can", "can't", "that",
            "this", "by", "as", "if", "so", "your", "my", "our", "their", "they", "we", "you"}


def bare(word: str) -> str:
    return re.sub(r"[^\w']", "", word).lower()


def to_phrases(words: list[dict]) -> list[dict]:
    """Chunk into 2-4 word cards at natural breaks.

    A card closes at punctuation, or at MAX_WORDS, or at a pause in the audio of
    more than 0.25s; it is pushed one word further when it would end on a weak word.
    """
    phrases, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        gap = (nxt["start"] - w["end"]) if nxt else 1
        punct = re.search(r"[.!?,;:]$", w["text"])
        full = len(cur) >= MAX_WORDS
        weak = bare(w["text"]) in WEAK_END
        if nxt is None or punct or gap > 0.25 or (full and not weak) or len(cur) >= MAX_WORDS + 1:
            phrases.append(cur)
            cur = []
    merged = []
    for p in phrases:  # fold one-word fragments into the previous card
        if merged and len(p) == 1 and len(merged[-1]) < MAX_WORDS and not re.search(r"[.!?]$", merged[-1][-1]["text"]):
            merged[-1].extend(p)
        else:
            merged.append(p)
    return [{"start": p[0]["start"], "end": p[-1]["end"], "words": p} for p in merged]


def align(text: str, timed: list[dict]) -> list[dict]:
    """Keep the script's exact words, take the timings from the transcription."""
    words = text.split()
    if len(words) != len(timed):
        sys.exit(f"timings have {len(timed)} words, text has {len(words)}; fix the spec text")
    return [{"text": w, "start": t["start"], "end": t["end"]} for w, t in zip(words, timed)]


def icon_markup(spec: dict) -> dict:
    """Inline the inner SVG of every Lucide icon the diagram uses, so colour is styleable."""
    names = {n["icon"] for n in spec.get("nodes", {}).values()} | {b["icon"] for b in spec.get("badges", [])}
    names |= {m["icon"] for g in spec.get("grids", []) for m in g.get("marks", [])}
    out = {}
    for n in names:
        f = SKILL / "assets" / "icons" / f"{n}.svg"
        if not f.exists():
            sys.exit(f"icon {n} missing: approve it with blog-images/scripts/pick_icon.py and copy it to assets/icons/")
        out[n] = re.search(r"<svg[^>]*>(.*)</svg>", f.read_text(), re.S).group(1).strip()
    return out


def chunk_by_spec(words: list[dict], chunks: list[str]) -> list[dict]:
    """Use the author's caption chunks exactly; they must cover the text word for word."""
    out, i = [], 0
    for c in chunks:
        n = len(c.split())
        part = words[i:i + n]
        if [w["text"] for w in part] != c.split():
            sys.exit(f"caption chunk {c!r} does not match the text at word {i}")
        out.append({"start": part[0]["start"], "end": part[-1]["end"], "words": part})
        i += n
    if i != len(words):
        sys.exit("caption chunks do not cover the whole text")
    return out


SAFE_X = (72, 920)       # YouTube's action rail covers the right edge
SAFE_Y = (290, 1440)     # top band and the bottom ~20% are covered
HEADER_BOTTOM = 470      # nothing overlaid may reach up into the two-line header
CAPTION_TOP = 1250       # notes must end above the captions
CAPTION_ROW = 1330       # top of the caption row (compact meters end above it)
MAX_CHUNK_CHARS = 19     # longer caption chunks run past x 920 at caption size
MAX_HEADER_CHARS = 26    # a longer header line wraps and runs into the diagram
MAX_NOTE_CHARS = 34      # a longer note wraps onto the captions
MIN_ARROW = 70           # shorter arrows read as stubs under their arrowheads
CHIP_LIFT = 84           # a chip's centre sits this far above node.y + dy (measured)
MIN_TEXT = 28            # smallest readable text on a phone (matches MIN_TEXT in src/Short.tsx)
CHROME_X = (48, 944)     # window/browser/terminal frames: content zone plus 24px of frame


def serif_width(text: str, size: float) -> float:
    """Width of a header line in Georgia Bold: measured from the system font when it is there
    (macOS, or the msttcorefonts package on Linux), otherwise estimated at 0.53 em a character."""
    try:
        from PIL import ImageFont
        for path in ("/System/Library/Fonts/Supplemental/Georgia Bold.ttf", "/usr/share/fonts/truetype/msttcorefonts/Georgia_Bold.ttf"):
            if Path(path).exists():
                return ImageFont.truetype(path, int(size)).getlength(text) - size * 0.02 * len(text)   # letter-spacing -1px at ~50px
    except ImportError:
        pass
    return len(text) * size * 0.53


def lint(spec: dict) -> list[str]:
    """Layout rules that reviewers kept catching by eye, checked before rendering.

    Edges are straight lines between card centres, so a diagonal edge lands at an odd
    angle on a card's corner: every edge must be horizontal or vertical. Cards stay
    inside the safe zone and never overlap; arrows are long enough to read; chips stay
    clear of the header and inside x 920; notes sit above the captions; caption chunks
    are short enough to fit the caption width."""
    errs = []
    for st in spec.get("states", []):
        at, nodes = st["at"], st.get("nodes", {})
        box = {}
        for nid, n in nodes.items():
            h = n.get("h", n["w"] * 1.18)
            l, r, t, b = n["x"] - n["w"] / 2, n["x"] + n["w"] / 2, n["y"] - h / 2, n["y"] + h / 2
            box[nid] = (l, r, t, b)
            if l < SAFE_X[0] or r > SAFE_X[1] or t < SAFE_Y[0] or b > SAFE_Y[1]:
                errs.append(f"{at}s: card {nid} ({l:.0f}-{r:.0f} x, {t:.0f}-{b:.0f} y) leaves the safe zone")
        ids = list(box)
        for i, a in enumerate(ids):
            for b_ in ids[i + 1:]:
                A, B = box[a], box[b_]
                if A[0] < B[1] and B[0] < A[1] and A[2] < B[3] and B[2] < A[3]:
                    errs.append(f"{at}s: cards {a} and {b_} overlap")
        for e in st.get("edges", []):
            a, b_ = e[0], e[1]
            if a not in nodes or b_ not in nodes:
                continue
            A, B = nodes[a], nodes[b_]
            dx, dy = abs(B["x"] - A["x"]), abs(B["y"] - A["y"])
            style = e[2] if len(e) > 2 and isinstance(e[2], dict) else {}
            if style.get("route") == "curve":
                continue
            if style.get("route") == "elbow":
                if dx - (A["w"] + B["w"]) / 2 < MIN_ARROW:
                    errs.append(f"{at}s: elbow edge {a}->{b_} needs at least {MIN_ARROW}px between the cards")
                continue
            if min(dx, dy) > 40:
                errs.append(f"{at}s: edge {a}->{b_} is diagonal (dx {dx:.0f}, dy {dy:.0f}); line the cards up, or use route 'elbow' for a fan-out")
            elif dx >= dy and dx - (A["w"] + B["w"]) / 2 < MIN_ARROW:
                errs.append(f"{at}s: edge {a}->{b_} arrow is shorter than {MIN_ARROW}px")
            elif dy > dx and dy - (A.get("h", A["w"] * 1.18) + B.get("h", B["w"] * 1.18)) / 2 < MIN_ARROW:
                errs.append(f"{at}s: edge {a}->{b_} arrow is shorter than {MIN_ARROW}px")

    def node_at(nid: str, t: float):
        cur = None
        for st in spec.get("states", []):
            if st["at"] <= t and nid in st.get("nodes", {}):
                cur = st["nodes"][nid]
            elif st["at"] <= t:
                cur = None
        return cur

    for c in spec.get("chips", []):
        n = node_at(c["node"], c["at"])
        if not n:
            continue
        if c.get("between"):
            pair = [node_at(x, c["at"]) for x in c["between"]]
            if all(pair):
                n = {"x": (pair[0]["x"] + pair[1]["x"]) / 2, "y": (pair[0]["y"] + pair[1]["y"]) / 2}
        cx, cy = n["x"] + c.get("dx", 0), n["y"] - CHIP_LIFT + c.get("dy", 0)
        half = 9 * len(c["text"]) + 30
        if cy - 30 < HEADER_BOTTOM:
            errs.append(f"chip {c['text']!r} at {c['at']}s reaches up into the header (y ~{cy - 30:.0f})")
        if cx - half < SAFE_X[0] or cx + half > SAFE_X[1]:
            errs.append(f"chip {c['text']!r} at {c['at']}s runs outside x {SAFE_X[0]}-{SAFE_X[1]}")
    for nt in spec.get("notes", []):
        if nt["y"] > CAPTION_TOP:
            errs.append(f"note {nt['text']!r} at y {nt['y']} sits on the captions (keep y <= {CAPTION_TOP})")
    look = spec.get("_look")
    if look:
        hd = look["header"]
        for h in spec.get("headers", []):
            for part in ("title", "accent"):
                width = serif_width(h.get(part, "").replace("==", ""), hd["size"])
                for seg in re.findall(r"==(.+?)==", h.get(part, "")):
                    sw = serif_width(seg, hd["size"])
                    if hd["x"] + sw > SAFE_X[1]:
                        errs.append(f"header marker {seg!r} is about {sw:.0f}px on one line and runs past x {SAFE_X[1]}; shorten it")
                if hd.get("nowrap") and width > hd["w"]:
                    errs.append(f"header {part} {h.get(part)!r} is about {width:.0f}px wide on one line (max {hd['w']}); shorten it")
                elif width > hd["w"] * hd.get("lines", 2):
                    errs.append(f"header {part} {h.get(part)!r} wraps past {hd.get('lines', 2)} lines at {hd['size']}px; shorten it")
        cap_top = look["caption"]["y"]
        # The area the header block covers (eyebrow, title, accent, source), per header state.
        import math
        head_boxes = []
        for h in spec.get("headers", []):
            hh = 34 if look.get("eyebrow") == "inline" else 0
            for part in ("title", "accent"):
                if h.get(part):
                    lines = 1 if hd.get("nowrap") else math.ceil(len(h[part].replace("==", "")) * hd["size"] * 0.5 / hd["w"])
                    hh += lines * hd["size"] * 1.05
            hh += 41 if spec.get("source") else 0
            top = hd["y"] - hh if hd.get("anchor") == "bottom" else hd["y"]
            head_boxes.append((top, top + hh))
        chrome = look.get("chrome") or []
        def box(kind, o, bottom):
            for top, bot in head_boxes:
                if o["y"] < bot and bottom > top and o["x"] < hd["x"] + hd["w"] and o["x"] + o["w"] > hd["x"]:
                    errs.append(f"{kind} at {o['at']}s (y {o['y']}-{bottom:.0f}) overlaps the header block (y {top:.0f}-{bot:.0f})")
                    break
            if o["x"] < SAFE_X[0] - 32 or o["x"] + o["w"] > SAFE_X[1] or o["y"] < SAFE_Y[0] or bottom > cap_top - 6:
                errs.append(f"{kind} at {o['at']}s (x {o['x']}-{o['x'] + o['w']}, y {o['y']}-{bottom:.0f}) leaves x {SAFE_X[0]}-{SAFE_X[1]}, y {SAFE_Y[0]}-{cap_top}")
            # Content that starts inside a terminal, browser or tab must end inside it too (chrome has a fixed height).
            for c in chrome:
                if c["kind"] in ("window", "app") and c["h"] > 900:
                    continue      # full-height windows hold the whole layout
                if c["x"] <= o["x"] < c["x"] + c["w"] and c["y"] <= o["y"] < c["y"] + c["h"] and bottom > c["y"] + c["h"] - 10:
                    errs.append(f"{kind} at {o['at']}s ends at y {bottom:.0f}, past its {c['kind']} frame (bottom {c['y'] + c['h']}); "
                                f"move it up or override the look's chrome height")
        for b in spec.get("bigs", []):
            box("big", b, b["y"] + b["size"] + (40 if b.get("label") else 0))
        for rl in spec.get("rows", []):
            size = rl.get("size", 30 if rl["style"] == "table" else 36)
            per = {"table": 70, "steps": 104, "poll": size + 66}[rl["style"]]
            extra = (40 if rl.get("columns") else 0) + (40 if rl.get("title") else 0) + (60 if rl["style"] == "poll" or rl.get("bg") else 0)
            box(f"{rl['style']} rows", rl, rl["y"] + extra + per * len(rl["rows"]))
        for b in spec.get("bars", []):
            box("bars", b, b["y"] + (b["h"] if b["kind"] == "columns" else 170 * len(b.get("lanes", []))))
        for lg in spec.get("logs", []):
            box("log", lg, lg["y"] + lg["h"] if lg.get("h") else
                lg["y"] + len(lg["lines"]) * lg.get("size", 26) * 1.55 + (40 if lg.get("title") else 0) + 34)
        for tg in spec.get("tags", []):
            box("tag", tg, tg["y"] + tg.get("size", 48) * 2)
        for cl in spec.get("checklists", []):
            box("checklist", cl, cl["y"] + cl.get("h", 80 + 42 * len(cl["items"])))
        # Camera: content pushed by a zoom must stay above the captions and inside the frame, and a
        # move must finish before the video ends (a return mid-ease at the end looks cut off).
        dur_total = spec.get("duration") or 0
        bottoms = [hb[1] for hb in head_boxes]
        for k in ("bigs", "rows", "bars", "logs", "tags", "checklists"):
            for o in spec.get(k, []):
                bottoms.append(o["y"] + 60)
        for st in spec.get("states", []):
            for n in st.get("nodes", {}).values():
                bottoms.append(n["y"] + n.get("h", n["w"] * 1.18) / 2)
        low = max(bottoms) if bottoms else 0
        for ck in spec.get("camera", []):
            if ck["scale"] > 1.15:
                errs.append(f"camera at {ck['at']}s scales {ck['scale']}; keep it at or under 1.15 so text stays in the safe zone")
            pushed = ck["y"] + ck["scale"] * (low - ck["y"])
            if ck["scale"] > 1 and pushed > cap_top - 4:
                errs.append(f"camera at {ck['at']}s pushes content down to y {pushed:.0f}, under the captions (top {cap_top}); "
                            f"move its focus lower (y) or zoom less")
            right = ck["x"] + ck["scale"] * (SAFE_X[1] - ck["x"])
            if ck["scale"] > 1 and right > 1000:
                errs.append(f"camera at {ck['at']}s pushes text at x 920 out to x {right:.0f}; move its focus right or zoom less")
            if dur_total and ck["at"] + ck.get("dur", 0.9) > dur_total - 0.4:
                errs.append(f"camera at {ck['at']}s is still moving at the end; finish camera moves before {dur_total - 0.4:.1f}s")
    for h in ([] if look else spec.get("headers", [])):
        for part in ("title", "accent"):
            if len(h.get(part, "")) > MAX_HEADER_CHARS:
                errs.append(f"header {part} {h[part]!r} at {h['at']}s is {len(h[part])} characters (max {MAX_HEADER_CHARS}); it wraps into the diagram")
    for st in spec.get("states", []):
        for nid, n in st.get("nodes", {}).items():
            sub = n.get("sub", spec.get("nodes", {}).get(nid, {}).get("sub", ""))
            if spec.get("nodes", {}).get(nid, {}).get("kind") == "tile":
                continue      # a tile's sub is written below it, not inside
            if sub and len(sub) > n["w"] / 18:
                errs.append(f"{st['at']}s: card {nid} sub {sub!r} is too long for a {n['w']}px card (max {int(n['w'] / 18)} characters)")
    for nt in spec.get("notes", []):
        if len(nt["text"]) > MAX_NOTE_CHARS:
            errs.append(f"note {nt['text']!r} is {len(nt['text'])} characters (max {MAX_NOTE_CHARS}); it wraps onto the captions")
    for g in spec.get("grids", []):
        rows = -(-g["count"] // g["cols"])
        gw = g["cols"] * g["size"] + (g["cols"] - 1) * g["gap"]
        gh = rows * g["size"] + (rows - 1) * g["gap"]
        l, r, t, b = g["x"] - gw / 2, g["x"] + gw / 2, g["y"], g["y"] + gh
        if l < SAFE_X[0] or r > SAFE_X[1] or t < HEADER_BOTTOM or b > CAPTION_TOP:
            errs.append(f"grid at {g['at']}s ({l:.0f}-{r:.0f} x, {t:.0f}-{b:.0f} y) leaves x {SAFE_X[0]}-{SAFE_X[1]}, y {HEADER_BOTTOM}-{CAPTION_TOP}")
    for m in spec.get("meters", []):
        if "w" in m:
            cx = m.get("x", (SAFE_X[0] + SAFE_X[1]) / 2)
            # a compact meter is about 200px tall (value, label, track, caption); the caption row starts at y 1330
            if cx - m["w"] / 2 < SAFE_X[0] or cx + m["w"] / 2 > SAFE_X[1] or m["y"] + 200 > CAPTION_ROW:
                errs.append(f"meter {m['label']!r} at {m['at']}s leaves the safe zone (compact meters are about 200px tall, above y {CAPTION_ROW})")
            if len(m["label"]) * 19 > m["w"] or len(m["caption"]) * 16 > m["w"]:
                errs.append(f"meter {m['label']!r}: label or caption too long for a {m['w']}px meter")
    for ch in spec.get("chunks", []):
        if len(ch) > MAX_CHUNK_CHARS:
            errs.append(f"caption chunk {ch!r} is {len(ch)} characters (max {MAX_CHUNK_CHARS}); split it")
    errs += text_size_errors(spec)
    if look:
        for c in look.get("chrome") or []:
            if c["x"] < CHROME_X[0] or c["x"] + c["w"] > CHROME_X[1]:
                errs.append(f"look chrome {c['kind']} spans x {c['x']}-{c['x'] + c['w']}; frames may sit at most 24px outside "
                            f"the content zone (x {CHROME_X[0]}-{CHROME_X[1]}), or they run under YouTube's action rail")
    return errs


def text_size_errors(spec: dict) -> list[str]:
    """No on-screen text under MIN_TEXT px: spec sizes, and card labels that shrink to fit their card."""
    errs = []
    for kind, default in (("logs", MIN_TEXT), ("tags", 48), ("rows", 30)):
        for o in spec.get(kind, []):
            size = o.get("size", 36 if kind == "rows" and o.get("style") != "table" else default)
            if size < MIN_TEXT:
                errs.append(f"{kind[:-1]} at {o['at']}s uses size {size}; text under {MIN_TEXT}px is unreadable on a phone")
    for g in spec.get("grids", []):
        if g.get("stamps") and g["size"] * 0.22 < MIN_TEXT:
            errs.append(f"grid at {g['at']}s: stamp text is {g['size'] * 0.22:.0f}px; use tiles of at least {MIN_TEXT / 0.22:.0f}px")
    defs = spec.get("nodes", {})
    seen = set()
    for st in spec.get("states", []):
        for nid, n in st.get("nodes", {}).items():
            d = defs.get(nid, {})
            label = str(n.get("label", d.get("label", "")))
            if not label or d.get("kind") == "hub" or n.get("row"):
                continue
            w, h = n["w"], n.get("h", n["w"] * 1.18)
            if d.get("kind") == "tile":
                size = min(w * 0.42, h * 0.5, w * 0.86 / (len(label) * 0.62))
            elif spec.get("_look", {}).get("cards") in ("glow", "dark"):
                continue      # fixed sizes in the template, already at or above MIN_TEXT
            else:
                size = min(w * 0.175, w * 0.86 / (max(len(x) for x in label.split(" ")) * 0.7))
            if size < MIN_TEXT - 0.5 and (nid, label, w) not in seen:
                seen.add((nid, label, w))
                errs.append(f"{st['at']}s: card {nid} label {label!r} shrinks to {size:.0f}px in a {w:.0f}px card "
                            f"(min {MIN_TEXT}); widen the card or shorten the label")
    return errs


def caption_warnings(chunks: list[dict]) -> list[str]:
    """A caption line needs about 0.5 s plus 0.3 s a word to be read.
    Warn only: the pace follows the voiceover, so the fix is fewer words per chunk, not a slower read."""
    out = []
    for i, c in enumerate(chunks):
        n = len(c["words"])
        need = 0.5 + 0.3 * n if n > 1 else 0.4
        on = (chunks[i + 1]["start"] if i + 1 < len(chunks) else c["end"] + 0.5) - c["start"]   # shown until the next one
        if on + 0.05 < need:
            text = " ".join(w["text"] for w in c["words"])
            out.append(f"caption {text!r} shows {on:.2f}s, under its {need:.2f}s read time; split it or merge a short neighbour")
    return out


def load_looks(config: dict) -> dict:
    looks = json.loads((SKILL / "assets" / "looks.json").read_text())
    for name, over in config.get("video", {}).get("looks", {}).items():
        looks[name] = {**looks.get(name, {}), **over}
    return looks


def resolve_look(spec: dict, looks: dict) -> dict | None:
    """A preset name or {"preset": name, ...overrides}; nested dicts (header, caption) merge."""
    lk = spec.get("look")
    if not lk:
        return None
    if isinstance(lk, str):
        lk = {"preset": lk}
    name = lk.get("preset")
    if name and name not in looks:
        sys.exit(f"look preset {name!r} not in assets/looks.json ({', '.join(k for k in looks if not k.startswith('_'))})")
    out = json.loads(json.dumps(looks.get(name, {}))) if name else {}
    for k, v in lk.items():
        if k == "preset":
            continue
        out[k] = {**out[k], **v} if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    out["_preset"] = name
    return out


def previous_look(spec_path: Path) -> str | None:
    """The preset of the Short published just before this one (folders are numbered)."""
    me = spec_path.parent
    m = re.match(r"(\d+)-", me.name)
    if not m:
        return None
    for d in sorted(me.parent.glob("*-*"), reverse=True):
        n = re.match(r"(\d+)-", d.name)
        if n and int(n.group(1)) < int(m.group(1)):
            for f in d.glob("*.json"):
                try:
                    data = json.loads(f.read_text())
                except (json.JSONDecodeError, UnicodeDecodeError):
                    continue
                if not isinstance(data, dict) or "states" not in data:
                    continue  # word timings, upload results, thumbnail specs: not the Short's spec
                lk = data.get("look")
                return lk if isinstance(lk, str) else (lk or {}).get("preset") if lk else None
            return None
    return None


def main() -> None:
    argv = sys.argv[1:]
    still = None
    if "--still" in argv:
        i = argv.index("--still")
        still = [float(x) for x in argv[i + 1].split(",")]
        del argv[i:i + 2]
    args = [a for a in argv if not a.startswith("--")]
    spec_path = Path(args[0]).resolve()
    spec = json.loads(spec_path.read_text())
    config = json.loads((REPO / "config.json").read_text())
    look = resolve_look(spec, load_looks(config))
    if look:
        spec["_look"] = look
        prev = previous_look(spec_path)
        if prev and prev == look["_preset"]:
            print(f"warning: the previous Short also used the {prev!r} look; vary the frame (YouTube's inauthentic-content rule)", file=sys.stderr)
    problems = lint(spec)
    if problems:
        print("Layout check failed (fix the spec; --no-lint skips this for old specs):", file=sys.stderr)
        for p in problems:
            print("  - " + p, file=sys.stderr)
        if "--no-lint" not in sys.argv:
            sys.exit(1)
    light = config["brand"]["diagram"]["light"]
    darkp = config["brand"]["diagram"]

    audio_src = REPO / spec["audio"] if spec.get("audio") else None
    total = duration(audio_src) if audio_src else float(spec.get("duration") or len(spec["text"].split()) / 2.6 + 1)
    words = (align(spec["text"], json.loads((REPO / spec["timings"]).read_text())) if spec.get("timings")
             else estimate_words(spec["text"], total))

    phrases = chunk_by_spec(words, spec["chunks"]) if spec.get("chunks") else to_phrases(words)
    for w in caption_warnings(phrases):
        print("warning: " + w, file=sys.stderr)
    video_dir = config.get("output", {}).get("videoDir", "video-data")
    cache = REPO / video_dir / ".cache" / "shorts"
    public = cache / "public"
    (public / "audio").mkdir(parents=True, exist_ok=True)
    shutil.copytree(SKILL / "assets" / "fonts", public / "fonts", dirs_exist_ok=True)
    audio_name = None
    if audio_src:
        audio_name = f"audio/{spec_path.stem}{audio_src.suffix}"
        shutil.copy(audio_src, public / audio_name)
    badges_img = {}
    for key, field in (("dark", "markDark"), ("lines", "mark")):
        src = config["brand"].get(field)
        if src and (REPO / src).exists():
            dst = f"brand/{key}{Path(src).suffix}"
            (public / "brand").mkdir(exist_ok=True)
            shutil.copy(REPO / src, public / dst)
            badges_img[key] = dst

    blog = config["channels"]["blog"]["url"]
    props = {
        "brand": {k: light[k] for k in
                  ("canvas", "surface", "stroke", "textPrimary", "textMuted", "accentA", "accentB")}
                 | {"brandName": config["identity"]["brandName"],
                    "url": re.sub(r"^https?://", "", blog),
                    "ok": light.get("accentSuccess", light["accentA"]), "warn": light["accentB"],
                    "danger": light.get("accentDanger", light["accentB"])},
        # Dark looks: the problem colour is the danger red, amber is the warning tone.
        "brandDark": {"canvas": darkp["canvas"], "surface": darkp["surface"], "stroke": darkp["stroke"],
                      "textPrimary": darkp["textPrimary"], "textMuted": darkp["textMuted"], "accentA": darkp["accentA"],
                      "accentB": darkp.get("accentDanger", darkp["accentB"]), "ok": darkp.get("accentSuccess", darkp["accentA"]),
                      "warn": darkp["accentB"]},
        "badges_img": badges_img,
        "look": {k: v for k, v in look.items() if not k.startswith("_")} if look else None,
        "source": spec.get("source"),
        "bigs": spec.get("bigs", []), "rows": spec.get("rows", []), "bars": spec.get("bars", []),
        "logs": spec.get("logs", []), "tags": spec.get("tags", []), "cursor": spec.get("cursor", []),
        "groups": spec.get("groups", []), "checklists": spec.get("checklists", []), "camera": spec.get("camera", []),
        "eyebrow": spec["eyebrow"],
        "audio": audio_name,
        "durationSec": total,
        "phrases": phrases,
        "emphasis": [bare(w) for w in spec.get("emphasis", [])],
        "headers": spec["headers"],
        "nodes": spec["nodes"],
        "states": spec["states"],
        "packets": spec.get("packets", []),
        "chips": spec.get("chips", []),
        "badges": spec.get("badges", []),
        "meters": spec.get("meters", []),
        "notes": spec.get("notes", []),
        "dividers": spec.get("dividers", []),
        "grids": spec.get("grids", []),
        "icons": icon_markup(spec),
    }
    work = cache / "props"
    work.mkdir(parents=True, exist_ok=True)
    props_path = work / f"{spec_path.stem}.props.json"
    props_path.write_text(json.dumps(props, indent=1))

    if "--props" in sys.argv:
        print(props_path)
        print(public)
        return

    browser = playwright_shell()
    extra = [f"--browser-executable={browser}"] if browser else []
    if still is not None:
        for sec in still:
            png = spec_path.with_name(f"{spec_path.stem}-f{sec:g}.png")
            subprocess.run(["npx", "remotion", "still", "src/index.ts", "Short", str(png), f"--frame={round(sec * 30)}",
                            f"--props={props_path}", f"--public-dir={public}", "--log=error", *extra], cwd=SKILL, check=True)
            print(png)
        return
    out = REPO / spec["out"] if "out" in spec else spec_path.with_suffix(".mp4")  # next to the spec, in the Short's own folder
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["npx", "remotion", "render", "src/index.ts", "Short", str(out),
           f"--props={props_path}", f"--public-dir={public}", "--codec=h264", "--log=error", *extra]
    subprocess.run(cmd, cwd=SKILL, check=True)
    print(out)


if __name__ == "__main__":
    main()
