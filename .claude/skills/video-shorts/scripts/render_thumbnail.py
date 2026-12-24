#!/usr/bin/env python3
"""Render a Short's custom thumbnail (1080x1920 PNG) from the `thumbnail` block of its spec.

    .venv/bin/python .claude/skills/video-shorts/scripts/render_thumbnail.py workspace/active/short-<slug>/working-files/<slug>.json

`thumbnail` block (see examples/example.json):
    tag        small label above the headline (default: the spec's eyebrow)
    lines      1-2 headline lines, dark ink
    hero       the one big word or number (the hook), drawn in a tone colour
    heroTone   "b" (problem colour, default) or "a" (accent)
    after      optional short line under the hero
    afterTone  optional "a" or "b": draw `after` in a tone colour (default dark ink)
    lineSize   optional starting font size of the headline lines in px (default 170; they still shrink to fit)
    heroSize   optional starting font size of the hero in px (default 340; it still shrinks to fit)
    figureBottom  optional px from the bottom edge to the figure (default 120); raise it to lift
               the figure out of the bottom 20% that shelf overlays cover
    figure     optional mini diagram:
               {"type": "chain", "nodes": [{"icon","label","chip"?,"tone"?}], "target"?: {"icon","label","tone"?}}
               {"type": "compare", "left": {"icon","label","note"?,"tone"?}, "right": {...}, "vs"?: "vs"}
               {"type": "grid", "cols": 5, "count": 20, "red": [13], "stamp"?: "PASS", "size"?: 130}

Output: <slug>-thumb.png in the Short's artifacts/, plus <slug>-thumb-small.png (270x480) next to the spec, the size a
viewer meets it at in the Shorts shelf, for review. Colours come from brand.diagram.light in
config.json. Icons must be approved ones in assets/icons/. Render scratch goes to
<output.contentDir>/.cache/shorts/thumb/; nothing is written inside the skill folder.
"""
import base64
import json
import re
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from shorts import place  # noqa: E402

SKILL = Path(__file__).resolve().parents[1]
REPO = SKILL.parents[2]


def main() -> None:
    spec_path = Path(sys.argv[1]).resolve()
    spec = json.loads(spec_path.read_text())
    if "thumbnail" not in spec:
        sys.exit("spec has no `thumbnail` block; see examples/example.json")
    th = dict(spec["thumbnail"])
    th.setdefault("tag", spec.get("eyebrow", ""))
    config = json.loads((REPO / "config.json").read_text())
    th["colors"] = config["brand"]["diagram"]["light"]

    fig = th.get("figure") or {}
    names = {n["icon"] for n in fig.get("nodes", [])}
    names |= {fig[k]["icon"] for k in ("target", "left", "right") if k in fig}
    th["icons"] = {}
    for n in names:
        f = SKILL / "assets" / "icons" / f"{n}.svg"
        if not f.exists():
            sys.exit(f"icon {n} missing: approve it with blog-images/scripts/pick_icon.py and copy it to assets/icons/")
        th["icons"][n] = re.search(r"<svg[^>]*>(.*)</svg>", f.read_text(), re.S).group(1).strip()

    content = config.get("output", {}).get("contentDir", "workspace")
    work = REPO / content / ".cache" / "shorts" / "thumb"
    work.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SKILL / "assets" / "fonts", work / "fonts", dirs_exist_ok=True)
    shutil.copy(SKILL / "assets" / "thumbnail.html", work / "thumbnail.html")
    (work / "spec.js").write_text("window.THUMB = " + json.dumps(th) + ";\n")

    out = place(spec_path, "artifacts", spec_path.stem + "-thumb.png")
    small = spec_path.with_name(spec_path.stem + "-thumb-small.png")
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 1080, "height": 1920})
        page.goto((work / "thumbnail.html").as_uri())
        page.wait_for_function("document.fonts.status === 'loaded' && window.LAYOUT")
        lay = page.evaluate("window.LAYOUT")
        page.screenshot(path=str(out))
        prev = b.new_page(viewport={"width": 270, "height": 480})
        data = base64.b64encode(out.read_bytes()).decode()
        prev.set_content(f'<body style="margin:0"><img src="data:image/png;base64,{data}" width="270" height="480"></body>')
        prev.wait_for_timeout(200)
        prev.screenshot(path=str(small))
        b.close()
    print("wrote", out.relative_to(REPO), "and", small.relative_to(REPO))
    if lay["textBottom"] > lay["figureTop"] - 40:
        sys.exit(f"layout: headline (bottom {lay['textBottom']:.0f}px) runs into the figure (top {lay['figureTop']:.0f}px); cut words or drop `after`")
    if lay["figureBottom"] > 1830:
        sys.exit("layout: figure runs off the bottom; use fewer nodes")


if __name__ == "__main__":
    main()
