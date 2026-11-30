#!/usr/bin/env python3
"""
Card-grid infographic: a JSON spec in, an on-brand SVG out.

    render_cardgrid.py spec.json out.svg

The layout is fixed (title band, numbered cards in a grid, footer) and every
colour comes from `brand.diagram` in config.json, so every infographic made with
it looks like part of the same set. That is the same reason the skill writes SVG
by hand rather than using an image model: nothing here can drift between runs.

Spec shape (see references/cardgrid.md for the rules on content):

    {
      "title": "8 kinds of AI guardrail",
      "subtitle": "and which family carries the weight",
      "size": "portrait",                 # portrait 1080x1350 | landscape 1600x900
      "columns": 2,                       # optional; default 2 portrait, 4 landscape
      "cards": [
        {"heading": "Input",
         "lines": ["Detector: injection classifier", "Control: length cap"],
         "tag": "Detector carries it", "tone": "b"}   # tone: a | b | muted
      ],
      "labels": {"Control": "a", "Detector": "b"},  # optional: colour "Label:" prefixes
      "lead": true,                       # optional: first line of each card in its accent
      "footer": "If the model's output can influence the decision, it's a detector.",
      "theme": "paper",                   # optional: "light" (brand.diagram.light) or
                                          # "paper" (light + brand.diagram.paper: tinted
                                          # canvas, serif title, brand.mark top right,
                                          # no dark bands); paper is the default style
      "frame": true,                      # optional: dark top/bottom bands (light theme)
      "eyebrow_left": "Terms & Tools", "eyebrow_right": "AI guardrails",
      "title_accent": "second headline line in the accent colour",
      "icons": true,                      # optional: per-card "icon": "<lucide name>"
      "layout": "split"                   # optional: exactly two cards side by side with
                                          # a "vs" mark between them, for A-vs-B posts
    }

Article cover (theme paper only): "size": "cover" gives a 1600x840 banner for the
blog, Medium, Dev.to and the newsletter header: eyebrow, mark, a large two-tone
serif title, an optional subtitle, and an optional row of up to 4 icon tiles
joined by arrows ("visual": [{"icon": "package", "label": "Module", "tone": "a"}]).

Only the standard library is required. When Pillow and fontconfig are present
(the repo's .venv has Pillow), text is measured from the real font files; without
them a deliberately wide estimate is used, so a spec can wrap or fit slightly
differently from one machine to another: always check the PNG.
"""

import base64
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

SIZES = {"portrait": (1080, 1350), "landscape": (1600, 900), "cover": (1600, 840)}
MARGIN = 48
GAP = 20
RADIUS = 8
STROKE_W = 1.5
# Bold and italic work once render_font() hands cairo a single family name.
BOLD = 700


def find_config(start: Path) -> tuple:
    for folder in [start, *start.parents]:
        candidate = folder / "config.json"
        if candidate.is_file():
            return json.loads(candidate.read_text()), folder
    sys.exit("ERROR: config.json not found above " + str(start))


def wrap(text: str, max_chars: int) -> list:
    """Greedy word wrap. Width is estimated from character count, which holds for
    the system sans-serif stack at these sizes; check the PNG anyway."""
    words, lines, current = text.split(), [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) <= max_chars or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


_FONTS = {}


def _font(family: str, size: float, bold: bool):
    """The real font file for a family, via fontconfig and Pillow, when both are
    present (the repo's .venv has Pillow). None means: use the estimate."""
    key = (family, bold)
    if key not in _FONTS:
        _FONTS[key] = None
        try:
            import subprocess
            from PIL import ImageFont   # optional; the renderer works without it
            # The face index matters: in a .ttc collection the bold face is
            # not index 0, and the regular face measures about 6% narrower.
            found = subprocess.run(["fc-match", "-f", "%{file}|%{index}", f"{family}:bold" if bold else family],
                                   capture_output=True, text=True, timeout=5).stdout.strip()
            path, _, index = found.partition("|")
            if path:
                _FONTS[key] = (ImageFont, path, int(index or 0))
        except Exception:
            pass
    found = _FONTS[key]
    if not found:
        return None
    image_font, path, index = found
    size_key = (path, index, max(1, round(size)))
    if size_key not in _FONTS:
        try:
            _FONTS[size_key] = image_font.truetype(path, size_key[2], index=index)
        except Exception:
            _FONTS[size_key] = None
    return _FONTS[size_key]


def text_width(text: str, size: float, family: str, serif: bool = False, bold: bool = True) -> float:
    """Rendered width of a line. Measured from the font file when possible;
    otherwise a per-letter estimate, set wide on purpose so a line errs toward
    wrapping early rather than running into the mark."""
    f = _font(family, size, bold)
    if f is not None:
        return f.getlength(text)
    narrow, wide = set("iljtfr.,:;'!|()[] "), set("mwMW@%")
    table = (0.34, 1.05, 0.78, 0.60) if serif else (0.32, 0.95, 0.72, 0.58)
    w = 0.0
    for ch in text:
        if ch in narrow:
            w += table[0]
        elif ch in wide:
            w += table[1]
        elif ch.isupper() or ch.isdigit():
            w += table[2]
        else:
            w += table[3]
    return w * size


def wrap_px(text: str, max_px: float, size: float, family: str, serif: bool = False) -> list:
    words, lines, current = text.split(), [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if text_width(candidate, size, family, serif) <= max_px or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


ICON_DIR = Path(__file__).resolve().parents[1] / "assets" / "icons" / "lucide"


def render_font(stack: str) -> str:
    """cairosvg passes font-family straight to cairo, which cannot read a CSS
    fallback list: given one it silently uses a default face with no bold or
    italic. Use the first named family from the config stack instead."""
    skip = {"-apple-system", "blinkmacsystemfont", "system-ui", "sans-serif", "serif"}
    for part in stack.split(","):
        name = part.strip().strip('"').strip("'")
        if name and name.lower() not in skip:
            return name
    return "sans-serif"


def icon_el(name, x, y, size, color):
    """A Lucide icon (24x24 line art) at (x, y), scaled to size, stroked in color."""
    src = ICON_DIR / f"{name}.svg"
    if not src.is_file():
        sys.exit(f"ERROR: icon '{name}' not found in {ICON_DIR}")
    body = re.findall(r"<(?:path|line|polyline|polygon|circle|ellipse|rect)\b[^>]*/>", src.read_text())
    s = size / 24
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})" fill="none" '
            f'stroke="{color}" stroke-width="2" stroke-linecap="round" '
            f'stroke-linejoin="round">{"".join(body)}</g>')


def text_el(x, y, content, size, fill, font, weight=400, anchor="start"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family={quoteattr(font)} '
            f'font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}">{escape(content)}</text>')


def build(spec: dict, palette: dict, brand_line: str, site: str = "", mark_uri: str = "") -> str:
    width, height = SIZES[spec.get("size", "portrait")]
    portrait = width < height
    font = render_font(palette["fontStack"])
    tones = {"a": palette["accentA"], "b": palette["accentB"],
             "muted": palette["textMuted"]}
    used_accents = {c.get("tone", "a") for c in spec["cards"]} - {"muted"}
    if len(used_accents) > 2:
        sys.exit("ERROR: more than two accents; split the infographic.")

    cards = [dict(c) for c in spec["cards"]]   # local copies: parsing below must not touch the spec
    labels = spec.get("labels", {})          # e.g. {"Control": "a", "Detector": "b"}
    split = spec.get("layout") == "split"
    if split and len(cards) != 2:
        sys.exit("ERROR: layout 'split' takes exactly two cards (the A and the B).")
    # Split lines may carry their own marker icon: {"text": "...", "icon": "circle-check"}.
    # Keep the icons aside and use plain strings everywhere else.
    line_icons = []
    for c in cards:
        icons_here = []
        plain = []
        for n, line in enumerate(c.get("lines", [])):
            if isinstance(line, dict):
                if not split:
                    sys.exit("ERROR: per-line icons are only for layout 'split'.")
                text = line.get("text")
                if not isinstance(text, str) or not text.strip():
                    sys.exit(f"ERROR: a line object in card '{c['heading']}' has no text.")
                if n == 0 and spec.get("lead"):
                    sys.exit(f"ERROR: the lead line of card '{c['heading']}' takes no icon; write it as plain text.")
                if line.get("tone") not in (None, "good", "bad", "a", "b", "muted"):
                    sys.exit(f"ERROR: line tone {line.get('tone')!r} in card '{c['heading']}': "
                             "use good, bad, a, b or muted.")
                plain.append(text)
                icons_here.append((line.get("icon"), line.get("tone")))
            else:
                plain.append(line)
                icons_here.append(None)
        c["lines"] = plain
        line_icons.append(icons_here)
    cols = 2 if split else spec.get("columns", 2 if portrait else 4)
    gap = 76 if split else GAP   # room for the "vs" mark between the two panels
    rows = -(-len(cards) // cols)

    s = 1.0 if portrait else 1.05          # type scale
    title_size, sub_size = round(54 * s), round(26 * s)
    head_size, body_size, tag_size = round(28 * s), round(21 * s), round(18 * s)
    footer_size = round(22 * s)

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" '
           f'height="{height}" viewBox="0 0 {width} {height}">',
           f'<rect width="{width}" height="{height}" fill="{palette["canvas"]}"/>']

    # Paper layout: tinted canvas, no bands, one eyebrow line on the left, a
    # serif title, and the brand mark large in the top-right corner. It keeps
    # the framed layout's spacing (the 64px top and bottom rows) so both
    # styles share one grid.
    paper = spec.get("theme") == "paper"
    title_font = render_font(palette.get("titleFont", palette["fontStack"])) if paper else font
    mark = (160 if portrait else 150) if paper and mark_uri else 0

    # Framed layout: a dark band top and bottom, the same on every image, so
    # the series reads as a set (eyebrow labels top, brand and site bottom).
    frame = spec.get("frame", False) or paper
    band = 64 if frame else 0
    if paper:
        title_size = round(title_size * 0.75)   # serif runs wider; leave room for the mark
    elif frame:
        title_size = round(title_size * 0.85)   # the bands take room; keep the grid readable
    band_fill, band_text = palette["textPrimary"], palette["canvas"]
    if paper:
        # One eyebrow line that must stop short of the mark: drop the topic
        # first, then cut the series name (17px bold caps, 2px tracking).
        ew = (width - 22 - mark - 18 - MARGIN) if mark else (width - 2 * MARGIN)
        fits = lambda t: len(t) * (17 * 0.72 + 2) <= ew
        eyebrow = " · ".join(t for t in (spec.get("eyebrow_left", ""), spec.get("eyebrow_right", "")) if t)
        if not fits(eyebrow):
            eyebrow = spec.get("eyebrow_left", "") or spec.get("eyebrow_right", "")
        while eyebrow and not fits(eyebrow):
            eyebrow = eyebrow[:-2].rstrip() + "…"
        if eyebrow:
            out.append(f'<text x="{MARGIN}" y="{band / 2 + 6:.1f}" font-family={quoteattr(font)} '
                       f'font-size="17" font-weight="{BOLD}" letter-spacing="2" '
                       f'fill="{palette.get("eyebrow", palette["textMuted"])}">{escape(eyebrow.upper())}</text>')
        if mark:
            out.append(f'<image x="{width - 22 - mark}" y="12" width="{mark}" height="{mark}" '
                       f'href="{mark_uri}" xlink:href="{mark_uri}"/>')
    elif frame:
        out.append(f'<rect width="{width}" height="{band}" fill="{band_fill}"/>')
        for txt, x, anchor in ((spec.get("eyebrow_left", ""), MARGIN, "start"),
                               (spec.get("eyebrow_right", ""), width - MARGIN, "end")):
            if txt:
                out.append(f'<text x="{x}" y="{band / 2 + 6:.1f}" font-family={quoteattr(font)} '
                           f'font-size="17" font-weight="{BOLD}" letter-spacing="2" '
                           f'fill="{band_text}" text-anchor="{anchor}">{escape(txt.upper())}</text>')

    # Title block: headline, optional accent second line, subtitle
    y = band + MARGIN + title_size
    # The title stops short of the mark rather than running under it.
    title_w = (width - 22 - mark - 24 - MARGIN) if mark else (width - 2 * MARGIN)
    serif = title_font != font
    if paper:
        twrap = lambda t: wrap_px(t, title_w, title_size, title_font, serif)
    else:   # the other themes keep their original wrapping
        twrap = lambda t: wrap(t, int(title_w / (title_size * 0.5)))
    for line in twrap(spec["title"]):
        out.append(text_el(MARGIN, y, line, title_size, palette["textPrimary"], title_font, BOLD))
        y += title_size * 1.15
    if spec.get("title_accent"):
        for line in twrap(spec["title_accent"]):
            out.append(text_el(MARGIN, y, line, title_size, palette["accentA"], title_font, BOLD))
            y += title_size * 1.15
    if spec.get("subtitle"):
        out.append(text_el(MARGIN, y + 4, spec["subtitle"], sub_size, palette["textMuted"], font))
        y += sub_size + 8
    if mark:
        y = max(y, 12 + mark + title_size * 0.6)   # clear the mark before the divider
    if frame:
        y += 18
        out.append(f'<line x1="{MARGIN}" y1="{y:.1f}" x2="{width - MARGIN}" y2="{y:.1f}" '
                   f'stroke="{palette["stroke"]}" stroke-width="{STROKE_W}"/>')
    grid_top = y + 28

    # Takeaway: as large as fits on one line (down to 20px), then wrap; the
    # grid gets whatever height is left.
    # A source line ("Source: ...", "Sources: ...") is attribution, not the
    # takeaway: small and regular weight, wrapping to two lines if needed.
    is_source = spec.get("footer", "").lstrip().lower().startswith("source")
    footer_weight = 400 if is_source else BOLD
    fchars = lambda size: int((width - 2 * MARGIN) / (size * 0.55))
    if is_source:
        footer_size = 12
    else:
        footer_size = round(footer_size * 1.3)
        while footer_size > 20 and len(wrap(spec.get("footer", ""), fchars(footer_size))) > 1:
            footer_size -= 1
    footer_lines = wrap(spec.get("footer", ""), fchars(footer_size))
    footer_h = 22 + len(footer_lines) * footer_size * 1.25 + (14 if frame else 30)
    footer_top = height - (band + 8 if frame else MARGIN) - footer_h
    grid_bottom = footer_top - 24

    card_w = (width - 2 * MARGIN - (cols - 1) * gap) / cols
    card_h = (grid_bottom - grid_top - (rows - 1) * gap) / rows

    # Fit the type to the busiest card: shrink in steps rather than let a tag
    # overlap text. If it still doesn't fit at 80%, the card says too much.
    rad = 18

    def needed(card, head, body):
        # Same heading width as the drawing code below, including the icon's room.
        icon_w = round(head * 1.5) + 12 if spec.get("icons") and card.get("icon") else 0
        num_w = 14 if split else 2 * max(rad, round(head * 0.6)) + 14   # the numbered circle
        head_lines = wrap(card["heading"], int((card_w - 48 - num_w - icon_w) / (head * 0.55)))
        chars = int((card_w - 48) / (body * 0.52))
        h = 24 + 36 + 22 + (len(head_lines) - 1) * head * 1.15
        if split and icon_w:   # body starts below the icon, which is taller than one heading line
            h = max(h, 20 + round(head * 1.5) + 14 + 22)
        for line in card.get("lines", []):
            h += len(wrap(line, chars)) * body * 1.3 + body * 0.35
        side_tag = cols == 1 and not spec.get("icons")
        return h + (52 if card.get("tag") and not side_tag else 20)

    def split_hdr(card, head):
        """Offset from the panel top to the first body line's top, per card."""
        icon_w = round(head * 1.5) + 12 if spec.get("icons") and card.get("icon") else 0
        hl = wrap(card["heading"], int((card_w - 48 - 14 - icon_w) / (head * 0.55)))
        h = 82 + (len(hl) - 1) * head * 1.15
        if icon_w:
            h = max(h, 20 + round(head * 1.5) + 14)
        return h

    def split_rows(body, extra=0.0):
        """Row n's height, the taller of the two panels' row n, so rows align.
        Lines after the lead carry a marker, so they wrap in a narrower column."""
        full = int((card_w - 48) / (body * 0.52))
        marked = int((card_w - 48 - body * 1.4) / (body * 0.52))
        most = max(len(c.get("lines", [])) for c in cards)
        def rows(c, n):
            if n >= len(c.get("lines", [])):
                return 0
            chars = full if (n == 0 and spec.get("lead")) else marked
            return len(wrap(c["lines"][n], chars))
        return [max(rows(c, n) for c in cards) * body * 1.3 + body * 0.35 + extra for n in range(most)]

    def split_needed(head, body):
        tag_h = 52 if any(c.get("tag") for c in cards) else 20
        return max(split_hdr(c, head) for c in cards) + sum(split_rows(body)) + tag_h

    # Scale goes up as well as down: a two-card layout should fill its cards
    # rather than leave half of each one empty at phone size.
    base_head, base_body, base_tag = head_size, body_size, tag_size
    top_f = 1.6 if split else 2.0   # two tall panels: grow some, then spread the lines
    for step in range(26):
        f = round(top_f - 0.05 * step, 2)
        head_size, body_size = round(base_head * f), round(base_body * f)
        tag_size = round(base_tag * min(max(1.0, f), 1.4))
        worst = max(range(len(cards)), key=lambda n: needed(cards[n], head_size, body_size))
        room = card_h * 0.9 if f > 1 else card_h   # leave air when scaling up
        # A split is checked as aligned rows, which can be taller than either card alone.
        fit = split_needed(head_size, body_size) if split else needed(cards[worst], head_size, body_size)
        if fit <= room:
            break
    else:
        sys.exit(f"ERROR: card {worst + 1} ({cards[worst]['heading']}) has too much text "
                 "to fit; shorten its lines or use fewer cards.")
    max_chars = int((card_w - 48) / (body_size * 0.52))
    # Split panels are tall: share the spare height out between the lines so the
    # text spreads down the panel instead of leaving its lower half empty.
    spread, row_h, hdr = 0.0, [], 0.0
    if split:
        most = max(len(c.get("lines", [])) for c in cards) or 1
        spread = min(body_size * 1.3, max(0.0, (card_h * 0.88 - split_needed(head_size, body_size)) / most))
        # Both panels start their body at the same height and row n of each at the
        # same y, so the A and the B read across as a comparison.
        row_h = split_rows(body_size, spread)
        hdr = max(split_hdr(c, head_size) for c in cards)

    # Bottom tags share one size. A long tag may pull that size down a little
    # (to 80% of the scaled size); past that, the tag is too long: shorten it
    # rather than turn every card's tag into fine print.
    side_tags = cols == 1 and not spec.get("icons")
    tag_room = card_w - 24 - 38 - 16
    tagged = [(n, c["tag"]) for n, c in enumerate(cards) if c.get("tag")]
    if tagged and not side_tags:
        floor = max(14, round(tag_size * 0.8))
        widest = lambda sz: max(text_width(t, sz, font) for _, t in tagged)
        while tag_size > floor and widest(tag_size) > tag_room:
            tag_size -= 1
        for n, t in tagged:
            if text_width(t, tag_size, font) > tag_room:
                sys.exit(f"ERROR: card {n + 1}'s tag ({t!r}) is too long for the card; shorten it.")

    for i, card in enumerate(cards):
        r, c = divmod(i, cols)
        x = MARGIN + c * (card_w + gap)
        top = grid_top + r * (card_h + gap)
        tone = tones[card.get("tone", "a")]
        out.append(f'<rect x="{x:.1f}" y="{top:.1f}" width="{card_w:.1f}" '
                   f'height="{card_h:.1f}" rx="{RADIUS}" fill="{palette["surface"]}" '
                   f'stroke="{palette["stroke"]}" stroke-width="{STROKE_W}"/>')
        # Numbered badge, sized with the heading it sits beside (none in a split:
        # the two panels are alternatives, not steps)
        br = max(rad, round(head_size * 0.6))
        cx, cy = x + 24 + br, top + 24 + rad
        if split:
            cx, br = x + 24 - 14, 0
        else:
            out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{br}" fill="{tone}"/>')
            nsz = round(br * 1.1)
            out.append(text_el(cx, cy + nsz * 0.36, str(i + 1), nsz, palette["canvas"], font, BOLD, "middle"))
        icon_room = 0
        if spec.get("icons") and card.get("icon"):
            isz = round(head_size * 1.5)
            out.append(icon_el(card["icon"], x + card_w - 24 - isz, top + 20, isz, tone))
            icon_room = isz + 12
        head_chars = int((card_w - 48 - 2 * br - 14 - icon_room) / (head_size * 0.55))
        head_lines = wrap(card["heading"], head_chars)
        for k, part in enumerate(head_lines):
            out.append(text_el(cx + br + 14, cy + head_size * 0.36 + k * head_size * 1.15,
                               part, head_size, palette["textPrimary"], font, BOLD))
        # Body lines
        ly = top + 24 + 36 + 22 + body_size + (len(head_lines) - 1) * head_size * 1.15
        if split and icon_room:
            ly = max(ly, top + 20 + (icon_room - 12) + 14 + body_size)
        if split:
            ly = top + hdr + body_size
        ly0 = ly
        for n, line in enumerate(card.get("lines", [])):
            if split:
                ly = ly0 + sum(row_h[:n])
            if n == 0 and spec.get("lead"):
                # The first line is the card's key question, in the card's accent.
                for part in wrap(line, max_chars):
                    out.append(text_el(x + 24, ly, part, body_size, tone, font, BOLD))
                    ly += body_size * 1.3
                ly += body_size * 0.35 + spread
                continue
            if split:
                # A marker per line: the line's own icon, or a dot in the panel's colour.
                mk, mtone = (line_icons[i][n] or (None, None)) if n < len(line_icons[i]) else (None, None)
                msz = round(body_size * 0.95)
                if mk:
                    # A tick reads as a gain and a cross as a cost in either panel, so
                    # they take the success and danger colours, not the panel's.
                    ticks = {"circle-check", "check", "square-check", "badge-check"}
                    crosses = {"circle-x", "x", "square-x", "ban"}
                    meaning = mtone or ("good" if mk in ticks else "bad" if mk in crosses else None)
                    colour = {"good": palette.get("accentSuccess", tone),
                              "bad": palette.get("accentDanger", tone),
                              **tones}.get(meaning, tone)
                    out.append(icon_el(mk, x + 24, ly - body_size * 0.82, msz, colour))
                else:
                    out.append(f'<circle cx="{x + 24 + msz * 0.38:.1f}" cy="{ly - body_size * 0.34:.1f}" '
                               f'r="{body_size * 0.17:.1f}" fill="{tone}"/>')
                tx = x + 24 + body_size * 1.4
                label, _, rest = line.partition(": ")
                label_tone = labels.get(label) if rest else None
                for k, part in enumerate(wrap(line, int((card_w - 48 - body_size * 1.4) / (body_size * 0.52)))):
                    if k == 0 and label_tone:
                        out.append(
                            f'<text x="{tx:.1f}" y="{ly:.1f}" font-family={quoteattr(font)} '
                            f'font-size="{body_size}" fill="{palette["textPrimary"]}">'
                            f'<tspan fill="{tones[label_tone]}" font-weight="{BOLD}">'
                            f'{escape(label)}:</tspan> {escape(part[len(label) + 2:])}</text>')
                    else:
                        out.append(text_el(tx, ly, part, body_size, palette["textPrimary"], font))
                    ly += body_size * 1.3
                ly += body_size * 0.35 + spread
                continue
            label, _, rest = line.partition(": ")
            label_tone = labels.get(label) if rest else None
            for k, part in enumerate(wrap(line, max_chars)):
                if k == 0 and label_tone:
                    body = part[len(label) + 2:]
                    out.append(
                        f'<text x="{x + 24:.1f}" y="{ly:.1f}" font-family={quoteattr(font)} '
                        f'font-size="{body_size}" fill="{palette["textPrimary"]}">'
                        f'<tspan fill="{tones[label_tone]}" font-weight="{BOLD}">'
                        f'{escape(label)}:</tspan> {escape(body)}</text>')
                else:
                    out.append(text_el(x + 24, ly, part, body_size, palette["textPrimary"], font))
                ly += body_size * 1.3
            ly += body_size * 0.35 + spread
        # Tag: on the heading row for wide single-column cards, otherwise
        # pinned to the card's bottom edge
        if card.get("tag") and cols == 1 and not spec.get("icons"):
            # wide single-column card without an icon: the tag fits on the heading row
            out.append(text_el(x + card_w - 24, cy + tag_size * 0.36, card["tag"],
                               tag_size, tone, font, BOLD, "end"))
        elif card.get("tag"):
            tsz = tag_size
            ty = top + card_h - 22
            out.append(f'<rect x="{x + 24:.1f}" y="{ty - tsz * 0.38:.1f}" width="28" height="4" '
                       f'rx="2" fill="{tone}"/>')
            out.append(text_el(x + 24 + 38, ty, card["tag"], tsz, tone, font, BOLD))

    if split:
        # The "vs" mark sits in the gutter, level with the panels' middle.
        vx, vy = MARGIN + card_w + gap / 2, grid_top + card_h / 2
        out.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="30" fill="{palette["textPrimary"]}"/>')
        out.append(text_el(vx, vy + 8, "vs", 24, palette["canvas"], title_font, BOLD, "middle"))

    # Footer: the takeaway, then the brand line
    out.append(f'<line x1="{MARGIN}" y1="{footer_top:.1f}" x2="{width - MARGIN}" '
               f'y2="{footer_top:.1f}" stroke="{palette["stroke"]}" stroke-width="{STROKE_W}"/>')
    fy = footer_top + 22 + footer_size
    for line in footer_lines:
        out.append(text_el(MARGIN, fy, line, footer_size, palette["textPrimary"], font, footer_weight))
        fy += footer_size * 1.25
    if paper:
        out.append(f'<line x1="{MARGIN}" y1="{height - band}" x2="{width - MARGIN}" y2="{height - band}" '
                   f'stroke="{palette["stroke"]}" stroke-width="{STROKE_W}"/>')
        for txt, x, anchor in ((brand_line, MARGIN, "start"), (site, width - MARGIN, "end")):
            if txt:
                out.append(f'<text x="{x}" y="{height - band / 2 + 7:.1f}" '
                           f'font-family={quoteattr(font)} font-size="20" font-style="italic" '
                           f'fill="{palette["textMuted"]}" text-anchor="{anchor}">{escape(txt)}</text>')
    elif frame:
        out.append(f'<rect y="{height - band}" width="{width}" height="{band}" fill="{band_fill}"/>')
        for txt, x, anchor in ((brand_line, MARGIN, "start"), (site, width - MARGIN, "end")):
            if txt:
                out.append(f'<text x="{x}" y="{height - band / 2 + 7:.1f}" '
                           f'font-family={quoteattr(font)} font-size="20" font-style="italic" '
                           f'fill="{band_text}" text-anchor="{anchor}">{escape(txt)}</text>')
    else:
        out.append(text_el(width - MARGIN, height - MARGIN + 4, brand_line, base_tag,
                           palette["textMuted"], font, 400, "end"))
    out.append("</svg>")
    return "\n".join(out)


def build_cover(spec: dict, palette: dict, brand_line: str, site: str = "", mark_uri: str = "") -> str:
    """Article cover, 1600x840, in the paper style."""
    width, height = SIZES["cover"]
    m = 72
    font = render_font(palette["fontStack"])
    title_font = render_font(palette.get("titleFont", palette["fontStack"]))
    serif = title_font != font
    tones = {"a": palette["accentA"], "b": palette["accentB"], "muted": palette["textMuted"]}
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           f'<rect width="{width}" height="{height}" fill="{palette["canvas"]}"/>']
    mark = 220 if mark_uri else 0
    if mark:
        out.append(f'<image x="{width - 40 - mark}" y="32" width="{mark}" height="{mark}" '
                   f'href="{mark_uri}" xlink:href="{mark_uri}"/>')
    right = width - 40 - mark - 40 if mark else width - m
    eyebrow = " · ".join(t for t in (spec.get("eyebrow_left", ""), spec.get("eyebrow_right", "")) if t)
    fits = lambda t: len(t) * (22 * 0.72 + 3) <= right - m   # 22px bold caps, 3px tracking
    if not fits(eyebrow):
        eyebrow = spec.get("eyebrow_left", "") or spec.get("eyebrow_right", "")
    while eyebrow and not fits(eyebrow):
        eyebrow = eyebrow[:-2].rstrip() + "…"
    if eyebrow:
        out.append(f'<text x="{m}" y="78" font-family={quoteattr(font)} font-size="22" '
                   f'font-weight="{BOLD}" letter-spacing="3" '
                   f'fill="{palette.get("eyebrow", palette["textMuted"])}">{escape(eyebrow.upper())}</text>')

    for key in ("title",):
        if not spec.get(key):
            sys.exit(f"ERROR: a cover needs '{key}'.")
    visual = spec.get("visual", [])
    if len(visual) > 4:
        sys.exit("ERROR: a cover takes at most 4 visual tiles.")
    # Title: as large as fits in at most 4 lines between the eyebrow and the visual row
    bottom = (height - 64 - 40 - 150) if visual else (height - 64 - 60)
    accent = spec.get("title_accent", "")
    sub_lines = wrap_px(spec.get("subtitle", ""), right - m, 30, font) if spec.get("subtitle") else []
    if len(sub_lines) > 2:
        sys.exit("ERROR: the cover subtitle runs past two lines; shorten it.")
    sub_h = 14 + len(sub_lines) * 38 if sub_lines else 0
    for size in range(84, 39, -2):
        main_lines = wrap_px(spec["title"], right - m, size, title_font, serif)
        acc_lines = wrap_px(accent, right - m, size, title_font, serif) if accent else []
        if len(main_lines) + len(acc_lines) <= 4 and 130 + (len(main_lines) + len(acc_lines)) * size * 1.12 + sub_h <= bottom:
            break
    else:
        sys.exit("ERROR: the cover title does not fit in four lines; shorten it.")
    # Centre the title block between the eyebrow and the visual row (or footer).
    block = (len(main_lines) + len(acc_lines)) * size * 1.12 + sub_h
    y = 110 + max(0, (bottom - 110 - block) / 2) + size * 0.9
    for line in main_lines:
        out.append(text_el(m, y, line, size, palette["textPrimary"], title_font, BOLD))
        y += size * 1.12
    for line in acc_lines:
        out.append(text_el(m, y, line, size, palette["accentA"], title_font, BOLD))
        y += size * 1.12
    for n, line in enumerate(sub_lines):
        out.append(text_el(m, y + 14 + n * 38, line, 30, palette["textMuted"], font))

    if visual:
        tile_w, tile_h, arrow = 250, 120, 70
        vy = height - 64 - 40 - tile_h
        x = m
        for k, item in enumerate(visual):
            tone = tones[item.get("tone", "a")]
            out.append(f'<rect x="{x}" y="{vy}" width="{tile_w}" height="{tile_h}" rx="14" '
                       f'fill="{palette["surface"]}" stroke="{palette["stroke"]}" stroke-width="2"/>')
            out.append(icon_el(item["icon"], x + 24, vy + (tile_h - 48) / 2, 48, tone))
            label_w = tile_w - 88 - 16
            parts = wrap_px(item.get("label", ""), label_w, 26, font)
            if len(parts) > 2 or any(text_width(p, 26, font) > label_w for p in parts):
                sys.exit(f"ERROR: visual tile {k + 1}'s label ({item.get('label', '')!r}) "
                         "needs more than two short lines; shorten it.")
            for n, part in enumerate(parts):
                ly = vy + tile_h / 2 + 9 - (len(parts) - 1) * 15 + n * 30
                out.append(text_el(x + 88, ly, part, 26, palette["textPrimary"], font, BOLD))
            x += tile_w
            if k < len(visual) - 1:
                ay = vy + tile_h / 2
                out.append(f'<line x1="{x + 10}" y1="{ay}" x2="{x + arrow - 14}" y2="{ay}" '
                           f'stroke="{palette["textMuted"]}" stroke-width="3" stroke-dasharray="8 7"/>')
                out.append(f'<path d="M{x + arrow - 22},{ay - 9} L{x + arrow - 8},{ay} L{x + arrow - 22},{ay + 9}" '
                           f'fill="none" stroke="{palette["textMuted"]}" stroke-width="3" '
                           f'stroke-linecap="round" stroke-linejoin="round"/>')
                x += arrow

    out.append(f'<line x1="{m}" y1="{height - 64}" x2="{width - m}" y2="{height - 64}" '
               f'stroke="{palette["stroke"]}" stroke-width="{STROKE_W}"/>')
    for txt, x, anchor in ((brand_line, m, "start"), (site, width - m, "end")):
        if txt:
            out.append(f'<text x="{x}" y="{height - 26}" font-family={quoteattr(font)} font-size="22" '
                       f'font-style="italic" fill="{palette["textMuted"]}" text-anchor="{anchor}">{escape(txt)}</text>')
    out.append("</svg>")
    return "\n".join(out)


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: render_cardgrid.py spec.json out.svg", file=sys.stderr)
        return 64
    spec_path, out_path = Path(sys.argv[1]), Path(sys.argv[2])
    spec = json.loads(spec_path.read_text())
    config, root = find_config(Path(__file__).resolve().parent)
    palette = dict(config["brand"]["diagram"])
    theme = spec.get("theme")
    if theme in ("light", "paper"):
        palette.update(palette.get("light", {}))   # light overrides; missing keys fall back
    if theme == "paper":
        palette.update(palette.get("paper", {}))   # paper builds on light
    # The brand mark comes from config (brand.mark, a path from the repo root),
    # never from this skill folder, so each user's own mark is used.
    mark_uri = ""
    mark_rel = config.get("brand", {}).get("mark", "")
    if theme == "paper" and mark_rel:
        mark_path = root / mark_rel
        if not mark_path.is_file():
            sys.exit(f"ERROR: brand.mark not found: {mark_path}")
        mime = {".png": "image/png", ".svg": "image/svg+xml", ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg"}.get(mark_path.suffix.lower())
        if not mime:
            sys.exit(f"ERROR: brand.mark must be a PNG, SVG or JPEG: {mark_path}")
        mark_uri = f"data:{mime};base64," + base64.b64encode(mark_path.read_bytes()).decode()
    blog_url = config.get("channels", {}).get("blog", {}).get("url", "")
    site = blog_url.split("://", 1)[-1].rstrip("/")
    identity = config.get("identity", {})
    handle = config.get("channels", {}).get("x", {}).get("handle", "")
    brand_line = " · ".join(v for v in [identity.get("brandName", ""), handle] if v)
    if mark_uri and handle:
        brand_line = handle   # the mark already shows the brand name
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if spec.get("size") == "cover":
        if theme != "paper":
            sys.exit("ERROR: the cover size is built for theme 'paper'.")
        out_path.write_text(build_cover(spec, palette, brand_line, site, mark_uri))
    else:
        out_path.write_text(build(spec, palette, brand_line, site, mark_uri))
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
