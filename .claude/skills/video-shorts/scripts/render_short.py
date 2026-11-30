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
    for h in spec.get("headers", []):
        for part in ("title", "accent"):
            if len(h.get(part, "")) > MAX_HEADER_CHARS:
                errs.append(f"header {part} {h[part]!r} at {h['at']}s is {len(h[part])} characters (max {MAX_HEADER_CHARS}); it wraps into the diagram")
    for st in spec.get("states", []):
        for nid, n in st.get("nodes", {}).items():
            sub = n.get("sub", spec.get("nodes", {}).get(nid, {}).get("sub", ""))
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
    return errs


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    spec_path = Path(args[0]).resolve()
    spec = json.loads(spec_path.read_text())
    problems = lint(spec)
    if problems:
        print("Layout check failed (fix the spec; --no-lint skips this for old specs):", file=sys.stderr)
        for p in problems:
            print("  - " + p, file=sys.stderr)
        if "--no-lint" not in sys.argv:
            sys.exit(1)
    config = json.loads((REPO / "config.json").read_text())
    light = config["brand"]["diagram"]["light"]

    audio_src = REPO / spec["audio"]
    total = duration(audio_src)
    words = (align(spec["text"], json.loads((REPO / spec["timings"]).read_text())) if spec.get("timings")
             else estimate_words(spec["text"], total))

    video_dir = config.get("output", {}).get("videoDir", "video-data")
    cache = REPO / video_dir / ".cache" / "shorts"
    public = cache / "public"
    (public / "audio").mkdir(parents=True, exist_ok=True)
    shutil.copytree(SKILL / "assets" / "fonts", public / "fonts", dirs_exist_ok=True)
    audio_name = f"audio/{spec_path.stem}{audio_src.suffix}"
    shutil.copy(audio_src, public / audio_name)

    blog = config["channels"]["blog"]["url"]
    props = {
        "brand": {k: light[k] for k in
                  ("canvas", "surface", "stroke", "textPrimary", "textMuted", "accentA", "accentB")}
                 | {"brandName": config["identity"]["brandName"],
                    "url": re.sub(r"^https?://", "", blog)},
        "eyebrow": spec["eyebrow"],
        "audio": audio_name,
        "durationSec": total,
        "phrases": chunk_by_spec(words, spec["chunks"]) if spec.get("chunks") else to_phrases(words),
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

    out = REPO / spec["out"] if "out" in spec else spec_path.with_suffix(".mp4")  # next to the spec, in the Short's own folder
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["npx", "remotion", "render", "src/index.ts", "Short", str(out),
           f"--props={props_path}", f"--public-dir={public}", "--codec=h264", "--log=error"]
    browser = playwright_shell()
    if browser:
        cmd.append(f"--browser-executable={browser}")
    subprocess.run(cmd, cwd=SKILL, check=True)
    print(out)


if __name__ == "__main__":
    main()
