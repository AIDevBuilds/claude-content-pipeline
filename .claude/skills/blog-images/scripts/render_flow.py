#!/usr/bin/env python3
"""
Flow diagram: a JSON spec in, an interactive HTML page and (optionally) a PNG out.

    render_flow.py spec.json out.html [--png out.png] [--gif out.gif] [--mp4 out.mp4]

For processes: numbered step cards with icon tiles, a check chip and a corner chip,
dashed arrows from each step to the next (rows snake so each row ends where the next
begins), curved "loop" arrows for rework, and an optional legend (off by default). The layout and styling are
fixed in assets/flow/template.html; every colour, the fonts, the brand mark and the
footer come from config.json (brand.diagram.light + brand.diagram.paper, brand.mark,
channels.x.handle, channels.blog.url). Nothing here is drawn by an image model.

The HTML is the interactive version (click a step to open its detail, hover to
light its arrows, one column on a phone). The PNG is the same page rendered at a
fixed size in headless Chromium; text that doesn't fit stops the render with an
error instead of being cropped.

Motion (optional, for a GIF or MP4): "style": "track" draws a rail along the rows with
label pills riding it (light paper palette); "style": "glow" draws a lit line with
glowing dots running along it (dark palette, brand.diagram). Leave "style" out for
a still diagram. The last frame meets the first, so the GIF loops without a jump.

Spec shape (rules on content: references/flow.md):

    {
      "style": "track",               # optional: track | glow (motion); omit for still
      "moving": ["Article", "X post"],# track: the labels that ride the rail (2 to 6)
      "dots": 3,                      # glow: how many dots run the line (1 to 6)
      "size": "landscape",            # landscape 1600x900 | portrait 1080x1350
      "columns": 5,                   # optional; default 5 landscape, 2 portrait
      "snake": true,                  # optional; odd rows run right to left (default)
      "numbers": true,                # optional; "01", "02" above each step title
      "eyebrow_left": "Series", "eyebrow_right": "Topic",
      "title": "Dark headline line", "title_accent": "Accent line",
      "subtitle": "optional one line",
      "steps": [
        {"id": "plan", "title": "Plan", "icon": "file-search",
         "text": "One or two short lines",
         "kind": "a",                 # a | b | ok | muted (colour of tile and highlight)
         "highlight": false,          # thick border + tinted card
         "check": "what passes here", # optional green chip at the bottom
         "chip": {"text": "Gate", "icon": "user", "tone": "b", "solid": false},
         "detail": "Longer note, shown only on the interactive page when clicked"}
      ],
      "edges": [{"from": "review", "to": "write", "label": "REVISE"}],
      "legend": [{"kind": "a", "label": "Agent"}, {"line": "loop", "label": "Rework"}],
      "note": "Takeaway, or 'Sources: ...' (rendered small)"
    }
"""

import argparse
import base64
import json
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
TEMPLATE = SKILL / "assets" / "flow" / "template.html"
ICON_DIR = SKILL / "assets" / "icons" / "lucide"
SIZES = {"landscape": (1600, 900), "portrait": (1080, 1350)}
KINDS = {"a", "b", "ok", "muted"}
MAX_STEPS = 12


def die(msg):
    sys.exit(f"ERROR: {msg}")


def find_config(start: Path):
    """The repo this skill lives in first (SKILL is .claude/skills/<name>), then the
    current folder, then the spec's folder and its parents; a copy of the skill
    outside a repo still finds its config from where it is run."""
    for folder in [SKILL.parents[2], Path.cwd(), start, *start.parents]:
        f = folder / "config.json"
        if f.is_file():
            return json.loads(f.read_text(encoding="utf-8")), folder
    die("config.json not found (looked in the repo, the current folder and above the spec)")


def icon(name):
    src = ICON_DIR / f"{name}.svg"
    if not src.is_file():
        die(f"icon '{name}' not found in {ICON_DIR}; pick one with scripts/pick_icon.py")
    return "".join(re.findall(r"<(?:path|line|polyline|polygon|circle|ellipse|rect)\b[^>]*/>", src.read_text()))


def rgba(hex_colour, alpha):
    h = hex_colour.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


def theme_css(cfg, width, height, portrait, dark=False, moving=False):
    d = cfg.get("brand", {}).get("diagram", {})
    light, paper = d.get("light") or {}, d.get("paper") or {}
    if not dark and (not light or not paper):
        die("config brand.diagram.light and brand.diagram.paper are both needed")
    need = ["textPrimary", "textMuted", "accentA", "accentB", "accentSuccess", "stroke"]
    src = d if dark else light
    missing = [k for k in need + (["canvas", "surface"] if dark else []) if k not in src]
    if missing:
        die(("config brand.diagram" if dark else "config brand.diagram.light") + " is missing " + ", ".join(missing))
    a, b, ok, muted = src["accentA"], src["accentB"], src["accentSuccess"], src["textMuted"]
    k = 2.0 if dark else 1.0   # tints need more strength on a dark canvas
    v = {
        "--w": f"{width}px", "--h": f"{height}px",
        "--canvas": src["canvas"] if dark else paper.get("canvas", light.get("canvas", "#FFFFFF")),
        "--surface": src["surface"] if dark else paper.get("surface", "#FFFFFF"),
        "--stroke": src["stroke"] if dark else paper.get("stroke", light["stroke"]),
        "--eyebrow": muted if dark else paper.get("eyebrow", muted),
        "--text": src["textPrimary"], "--muted": muted,
        "--a": a, "--a-soft": rgba(a, .06 * k), "--a-line": rgba(a, .45), "--chip-a": rgba(a, .08 * k),
        "--b": b, "--b-soft": rgba(b, .08 * k), "--b-line": rgba(b, .5), "--chip-b": rgba(b, .07 * k),
        "--ok": ok, "--ok-soft": rgba(ok, .07 * k), "--ok-line": rgba(ok, .45),
        "--muted-soft": rgba(muted, .08 * k), "--muted-line": rgba(muted, .45), "--wire": rgba(muted, .75), "--focus": rgba(a, .35),
        "--rail": rgba(muted, .22 if dark else .13), "--rail-dot": rgba(muted, .55),
        "--font": d.get("fontStack", "-apple-system, Helvetica, Arial, sans-serif"),
        "--title-font": d.get("fontStack", "sans-serif") if dark else paper.get("titleFont", "Georgia, serif"),
        "--title-size": "44px" if portrait else "46px",
        "--mark": "150px" if portrait else "140px",
        "--step-size": "24px" if portrait else "21px", "--body-size": "18px" if portrait else "16px",
        "--cgap": ("120px" if portrait else "96px") if moving else ("48px" if portrait else "60px"), "--rgap": "78px" if moving else "64px", "--ftop": "56px",
    }
    return " ".join(f"{k}: {val};" for k, val in v.items())


def load_mark(cfg, root, dark=False):
    brand = cfg.get("brand", {})
    rel = (brand.get("markDark") if dark else "") or brand.get("mark", "")
    if dark and rel and not brand.get("markDark"):
        print("WARNING: brand.markDark is not set; using brand.mark on the dark canvas. Check the badge is visible.")
    if not rel:
        return ""
    p = (root / rel).resolve()
    if not p.is_file():
        die(f"brand.mark points to {rel}, which does not exist")
    mime = {".png": "image/png", ".svg": "image/svg+xml", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}.get(p.suffix.lower())
    if not mime:
        die("brand.mark must be a PNG, SVG or JPEG")
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def build_data(spec, cfg, root, mode):
    size = spec.get("size", "landscape")
    if size not in SIZES:
        die(f"size must be one of {', '.join(SIZES)}")
    portrait = size == "portrait"
    steps = spec.get("steps") or []
    if not spec.get("title"):
        die("the spec needs a title")
    if not 2 <= len(steps) <= MAX_STEPS:
        die(f"a flow needs 2 to {MAX_STEPS} steps, got {len(steps)}")
    ids = set()
    out_steps = []
    for n, s in enumerate(steps, 1):
        sid = s.get("id") or f"s{n}"
        if sid in ids:
            die(f"step id '{sid}' is used twice")
        ids.add(sid)
        if not s.get("title"):
            die(f"step {n} has no title")
        if not s.get("icon"):
            die(f"step {n} ('{s['title']}') has no icon; every step gets one so the row reads as a set")
        kind = s.get("kind", "a")
        if kind not in KINDS:
            die(f"step {n} kind must be one of {', '.join(sorted(KINDS))}")
        st = {k: s[k] for k in ("title", "text", "check", "detail", "highlight") if k in s}
        st.update(id=sid, kind=kind, icon_svg=icon(s["icon"]))
        if "chip" in s:
            c = s["chip"] if isinstance(s["chip"], dict) else {"text": str(s["chip"])}
            if not c.get("text"):
                die(f"step {n} chip has no text")
            if c.get("tone", "b") not in {"a", "b"}:
                die(f"step {n} chip tone must be a or b")
            st["chip"] = {"text": c["text"], "tone": c.get("tone", "b"), "solid": bool(c.get("solid")),
                          "icon_svg": icon(c["icon"]) if c.get("icon") else ""}
        out_steps.append(st)

    cols = spec.get("columns", 2 if portrait else 5)
    if not isinstance(cols, int) or isinstance(cols, bool) or not 1 <= cols <= len(steps):
        die(f"columns must be a whole number from 1 to the number of steps ({len(steps)})")
    snake = spec.get("snake", True)
    if spec.get("style") and not snake:
        die("motion follows the snake layout; leave 'snake' on when 'style' is set")
    pos = {}
    for i, st in enumerate(out_steps):
        row, k = divmod(i, cols)
        pos[st["id"]] = (row, cols - 1 - k if snake and row % 2 else k)
    last_row = (len(out_steps) - 1) // cols
    occupied = set(pos.values())

    edges = []
    arcs = {}
    if not isinstance(spec.get("edges", []), list) or not all(isinstance(e, dict) for e in spec.get("edges", [])):
        die("edges must be a list of objects like {\"from\": \"a\", \"to\": \"b\"}")
    for e in spec.get("edges", []):
        for end in ("from", "to"):
            if e.get(end) not in ids:
                die(f"edge {end} '{e.get(end)}' is not a step id")
        if e["from"] == e["to"]:
            die("an edge can't start and end at the same step")
        order = [st["id"] for st in out_steps]
        if order.index(e["to"]) == order.index(e["from"]) + 1:
            die(f"edge {e['from']} -> {e['to']} repeats the 'next' arrow; loop edges go back or skip ahead")
        (r1, c1), (r2, c2) = pos[e["from"]], pos[e["to"]]
        # Only routes that stay off the cards: an arc over one row, a short line
        # between two stacked neighbours, or a curve round the outside column.
        if r1 == r2:
            if r1 > 0 and spec.get("style"):
                die(f"edge {e['from']} -> {e['to']}: a same-row loop arcs over its row, where the moving "
                    "line runs on any row but the first; put the loop in the first row or drop the motion")
            route = "arc"
            span = (min(c1, c2), max(c1, c2))
            for other in arcs.get(r1, []):
                if span[0] <= other[1] and other[0] <= span[1]:
                    die(f"edge {e['from']} -> {e['to']} overlaps another loop arc in the same row; keep one arc per stretch of a row")
            arcs.setdefault(r1, []).append(span)
        elif c1 == c2 and abs(r1 - r2) == 1:
            route = "stacked"
        elif c1 == c2 and c1 in (0, cols - 1) and all((r, c1) in occupied for r in range(min(r1, r2), max(r1, r2) + 1)):
            route = "left" if c1 == 0 else "right"
            if e.get("label"):
                die(f"edge {e['from']} -> {e['to']} curves round the outer side, where there is no room for a "
                    "label; drop the label (add a legend if the loop needs explaining) or use a stacked or same-row loop")
            if spec.get("style"):
                die(f"edge {e['from']} -> {e['to']} curves round the outer side, where the moving line turns; "
                    "make it a loop within one row or between stacked cards, or drop the motion")
        else:
            die(f"edge {e['from']} -> {e['to']} can't be drawn without crossing other cards "
                f"(row {r1 + 1} col {c1 + 1} to row {r2 + 1} col {c2 + 1}). Loops work within one row, "
                "between two cards stacked one above the other, or between cards in the outer column.")
        edges.append({"from": e["from"], "to": e["to"], "label": str(e.get("label", "")),
                      "solid": bool(e.get("solid")), "kind": "loop", "route": route})

    legend = spec.get("legend", [])
    if not isinstance(legend, list) or not all(isinstance(item, dict) for item in legend):
        die("legend must be a list of objects like {\"kind\": \"a\", \"label\": \"Agent\"}")
    labelled = {item.get("kind") for item in legend if item.get("kind")}
    used = {s["kind"] for s in out_steps if s.get("highlight") or s["kind"] != "a"} | {s["kind"] for s in out_steps}
    if legend:
        missing = sorted(used - labelled - {"muted"})
        if missing:
            die("legend is missing a label for kind " + ", ".join(missing) + " (every colour used needs one)")
        for item in legend:
            if not item.get("label"):
                die("every legend item needs a label")
            if item.get("kind") and item["kind"] not in KINDS:
                die(f"legend kind must be one of {', '.join(sorted(KINDS))}")
            if not item.get("kind") and item.get("line") not in ("next", "loop"):
                die("a legend item needs a 'kind' or a 'line' ('next' or 'loop')")
            if item.get("line") == "loop" and not edges:
                die("legend explains a loop arrow but the spec has no edges")
        if edges and not any(item.get("line") == "loop" for item in legend):
            die("the spec has loop arrows, so the legend needs a {\"line\": \"loop\"} item")
    # No legend is the default: the chips and loop labels on the cards carry the meaning.

    motion = None
    style = spec.get("style")
    if style == "track":
        items = spec.get("moving") or []
        if not 2 <= len(items) <= 6:
            die("style 'track' needs 2 to 6 labels in 'moving'")
        if any(len(str(x)) > 18 for x in items):
            die("keep each 'moving' label to 18 characters or fewer")
        motion = {"style": "track", "items": [str(x) for x in items], "speed": 260}
    elif style == "glow":
        n = spec.get("dots", 3)
        if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= 6:
            die("'dots' must be a whole number from 1 to 6")
        two = spec.get("two_tone", True)
        if not isinstance(two, bool):
            die("'two_tone' must be true or false (no quotes)")
        motion = {"style": "glow", "count": n, "two_tone": two, "speed": 300}
    elif style is not None:
        die("style must be 'track' or 'glow' (or left out for a still diagram)")

    channels = cfg.get("channels", {})
    handle = channels.get("x", {}).get("handle", "")
    site = re.sub(r"^https?://", "", channels.get("blog", {}).get("url", "")).rstrip("/")
    mark = load_mark(cfg, root, dark=style == "glow")
    brand = cfg.get("identity", {}).get("brandName", "")
    eyebrow = " · ".join(x for x in (spec.get("eyebrow_left"), spec.get("eyebrow_right")) if x)
    return {
        "mode": mode, "columns": cols, "snake": snake, "numbers": spec.get("numbers", True),
        "eyebrow": eyebrow, "title": spec["title"], "title_accent": spec.get("title_accent", ""),
        "subtitle": spec.get("subtitle", ""), "steps": out_steps, "edges": edges, "legend": legend,
        "note": spec.get("note", ""), "mark": mark, "brand": brand,
        "handle": handle if mark else " · ".join(x for x in (brand, handle) if x), "site": site,
        "check_svg": icon("check"), "motion": motion,
    }, SIZES[size], portrait


def page(spec, cfg, root, mode):
    data, (w, h), portrait = build_data(spec, cfg, root, mode)
    style = spec.get("style") or ""
    html = TEMPLATE.read_text(encoding="utf-8")
    # "<" escaped as \\u003c so no spec text can open or close a tag inside the script block
    blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    title = spec["title"] + (" " + spec["title_accent"] if spec.get("title_accent") else "")
    title = title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    css = theme_css(cfg, w, h, portrait, dark=style == "glow", moving=bool(style))
    values = {"/*__THEME__*/": css, "__MODE__": mode, "__STYLE__": style, "__TITLE__": title, "__DATA__": blob}
    # one pass, so a placeholder word inside the spec's own text is never replaced
    return re.sub("|".join(re.escape(k) for k in values), lambda m: values[m.group(0)], html), (w, h)


def render_png(html, size, out):
    try:
        from playwright.sync_api import sync_playwright
        from PIL import Image
    except ImportError:
        die("the PNG needs Playwright and Pillow from the repo's .venv (run ./setup.sh)")
    w, h = size
    tmp = out.with_suffix(".2x.png")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        pg = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
        pg.set_content(html, wait_until="load")
        pg.wait_for_function("window.__flowReady === true", timeout=15000)
        errors = pg.evaluate("window.__flowErrors")
        if errors:
            browser.close()
            die("the flow does not fit:\n  - " + "\n  - ".join(errors))
        pg.screenshot(path=str(tmp), clip={"x": 0, "y": 0, "width": w, "height": h})
        browser.close()
    Image.open(tmp).resize((w, h), Image.LANCZOS).save(out)
    tmp.unlink()


def render_motion(html, size, gif=None, mp4=None, fps=10, gif_width=None):
    """Capture one loop frame by frame (the page's clock is set, never left to run)
    and write a looping GIF and/or an MP4."""
    import io
    import shutil
    import subprocess
    import tempfile
    from playwright.sync_api import sync_playwright
    from PIL import Image
    w, h = size
    frames = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        pg = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        pg.set_content(html, wait_until="load")
        pg.wait_for_function("window.__flowReady === true", timeout=15000)
        errors = pg.evaluate("window.__flowErrors")
        if errors:
            browser.close()
            die("the flow does not fit:\n  - " + "\n  - ".join(errors))
        seconds = pg.evaluate("window.__loopSeconds || 0")
        pg.evaluate("window.__capturing = true")   # frames show the pulse; the PNG stays still
        # brand colours, plus each blended into the canvas, so the GIF palette keeps them
        swatch = pg.evaluate("""() => { const cs = getComputedStyle(document.documentElement);
            return ['--a','--b','--ok','--text','--muted','--canvas','--surface'].map(v => cs.getPropertyValue(v).trim()); }""")
        if not seconds:
            browser.close()
            die("this spec has no motion; set \"style\": \"track\" or \"glow\"")
        count = max(1, round(seconds * fps))
        for k in range(count):
            pg.evaluate(f"window.__setTime({k * seconds / count})")
            frames.append(Image.open(io.BytesIO(pg.screenshot(clip={"x": 0, "y": 0, "width": w, "height": h}))).convert("RGB"))
        browser.close()
    if gif:
        gw = gif_width or w
        small = [f.resize((gw, round(h * gw / w)), Image.LANCZOS) if gw != w else f for f in frames]
        # one shared palette, built from frames across the loop, so colours don't flicker or band
        picks = [small[i * len(small) // 6] for i in range(6)]
        strip = Image.new("RGB", (picks[0].width, picks[0].height * len(picks)))
        for i, f in enumerate(picks):
            strip.paste(f, (0, i * f.height))
        cols = [c for c in swatch if re.fullmatch(r"#[0-9a-fA-F]{6}", c)]
        if cols:
            base = swatch[5] if re.fullmatch(r"#[0-9a-fA-F]{6}", swatch[5]) else cols[0]   # --canvas
            canvas = Image.new("RGB", (1, 1), base).getpixel((0, 0))
            tiles = []
            for c in cols:
                rgb = Image.new("RGB", (1, 1), c).getpixel((0, 0))
                for a in (1.0, 0.7, 0.45, 0.25):
                    tiles.append(tuple(round(a * x + (1 - a) * y) for x, y in zip(rgb, canvas)))
            # each tile is large enough that median cut can't merge it away
            sw = Image.new("RGB", (strip.width, 60 * len(tiles)))
            for i, c in enumerate(tiles):
                sw.paste(c, (0, i * 60, strip.width, (i + 1) * 60))
            both = Image.new("RGB", (strip.width, strip.height + sw.height))
            both.paste(strip, (0, 0)); both.paste(sw, (0, strip.height))
            strip = both
        pal = strip.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
        q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in small]
        q[0].save(gif, save_all=True, append_images=q[1:], duration=round(1000 * seconds / count),
                  loop=0, optimize=True, disposal=1)
        print(f"Rendered {gif} ({gw}px, {count} frames, {seconds:.1f}s, {Path(gif).stat().st_size / 1e6:.1f} MB)")
    if mp4:
        ff = shutil.which("ffmpeg")
        if not ff:
            die("the MP4 needs ffmpeg on PATH")
        with tempfile.TemporaryDirectory() as tmp:
            for i, f in enumerate(frames):
                f.save(f"{tmp}/f{i:04d}.png")
            subprocess.run([ff, "-y", "-loglevel", "error", "-framerate", str(count / seconds),
                            "-i", f"{tmp}/f%04d.png", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", str(mp4)], check=True)
        print(f"Rendered {mp4} ({Path(mp4).stat().st_size / 1e6:.1f} MB)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("spec")
    ap.add_argument("out_html")
    ap.add_argument("--png", help="also render a PNG at the spec's fixed size (first frame if moving)")
    ap.add_argument("--gif", help="render one loop of the motion as a looping GIF")
    ap.add_argument("--mp4", help="render one loop of the motion as an MP4 (needs ffmpeg)")
    ap.add_argument("--fps", type=float, default=10, help="frames per second for GIF/MP4 (default 10)")
    ap.add_argument("--gif-width", type=int, help="scale the GIF to this width (smaller file)")
    args = ap.parse_args()
    spec_path = Path(args.spec).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    cfg, root = find_config(spec_path.parent)
    if args.png:
        html, size = page(spec, cfg, root, "static")
        render_png(html, size, Path(args.png))
        print(f"Rendered {args.png} ({size[0]}x{size[1]})")
    if args.gif or args.mp4:
        html, size = page(spec, cfg, root, "static")
        render_motion(html, size, args.gif, args.mp4, args.fps, args.gif_width)
    html, _ = page(spec, cfg, root, "live")
    Path(args.out_html).write_text(html, encoding="utf-8")
    print(f"Wrote {args.out_html} (interactive)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
