#!/usr/bin/env python3
"""Checks on a Short that a script can do, so the reviewers judge only what needs judgement.

    C=.claude/skills/video-shorts/scripts/check_short.py
    .venv/bin/python $C voice --script <slug>.script.md --transcript take1.transcript.words.json --audio take1.mp3 \\
        [--spec <slug>.json] [--timings <slug>.words.json] [--final]
    .venv/bin/python $C same <slug>.script.md        # or the spec <slug>.json, once it exists
    .venv/bin/python $C frames <slug>.json           # before the full render, and again after it

voice   The words that were heard against the approved script, pauses, length, pace next to the last 5 Shorts, loudness.
        The transcript must come from listening (speech to text). A file made by aligning the script to the audio always
        "matches", so one with "align" in its name is refused. --timings writes the word times for the spec, with the
        script's own words, once the words match. --final: the sound is finished, so loudness counts too.
same    Compares with the 10 Shorts before it: the picture without its labels, the sentences without their nouns, the
        subject, the look, the thumbnail and the title pattern.
frames  Looks at one frame a second in the real template: text outside its card, outside the safe area or on other
        text. If the video is there, also stretches of over 3 seconds in which only the captions move.

Exit 0 pass, 1 fail, 2 could not check (never a pass). A NOTE is for the reviewer to weigh.
"""
import argparse
import difflib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True      # nothing is written into the skill folder
HERE = Path(__file__).resolve().parent
MAX_WORDS, LENGTH = 110, (30, 45)
PAUSE_IN, PAUSE_STOP = 0.8, 1.3                 # seconds of silence inside a sentence, and after its end
LUFS, LUFS_TOL, PEAK = -15, 1.5, -1.0
# Measured on 24 Dec 2026 over all pairs of the first 11 Shorts: picture 0.09 at most, sentences 0.51, subject 0.15, and
# thumbnails at least 16 of 64 bits apart.
PICTURE, SENTENCES, SUBJECT, THUMB = (0.3, 0.5), (0.6, 0.72), (0.3, 0.45), (12, 7)   # (note, fail)
STILL = 3.0


class Report:
    def __init__(self): self.code = 0
    def line(self, kind, text): print(f"{kind}: {text}")
    def fail(self, text): self.line("FAIL", text); self.code = 1
    def open(self, text): self.line("COULD NOT CHECK", text); self.code = self.code or 2
    def note(self, text): self.line("NOTE", text)
    def ok(self, text): self.line("ok", text)


# ── words ─────────────────────────────────────────────────────────────────────
ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
        "eighteen nineteen").split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def say(n: int) -> str:
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + (" " + ONES[n % 10] if n % 10 else "")
    if n < 1000: return ONES[n // 100] + " hundred" + (" " + say(n % 100) if n % 100 else "")
    for size, name in ((10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand")):
        if n >= size: return say(n // size) + f" {name}" + (" " + say(n % size) if n % size else "")


def plain(word: str) -> list[str]:
    """A written word as the plain words that are spoken: 65% -> sixty five percent, trade-off -> trade off."""
    w = word.lower().replace("’", "'")
    money = "$" in w
    w = re.sub(r"(?<=\d),(?=\d{3})", "", w)
    w = re.sub(r"\d+(\.\d+)?", lambda m: " " + say(int(m[0].split(".")[0])) +
               (" point " + " ".join(ONES[int(d)] for d in m[1][1:]) if m[1] else "") + " ", w)
    w = w.replace("%", " percent ").replace("×", " times ").replace("$", "").replace("'", "")
    out = re.findall(r"[^\W_]+", w)
    return out + (["dollars"] if money else [])


def tokens(words: list[str]) -> list[tuple[str, int]]:
    """(plain word, index of the written word it came from); 'hundred and five' = 'hundred five'."""
    flat = [(p, i) for i, w in enumerate(words) for p in plain(w)]
    return [x for k, x in enumerate(flat) if not (x[0] == "and" and k and flat[k - 1][0] in ("hundred", "thousand")
                                                  and k + 1 < len(flat) and flat[k + 1][0] in ONES + TENS)]


def spoken(path: Path) -> str:
    """The voiceover text of a script, a spec or a plain text file."""
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json": return json.loads(text)["text"]
    if "[VOICEOVER]" not in text: return "" if path.suffix == ".md" else text
    parts = re.findall(r"\[VOICEOVER\]:?\s*(.*?)(?=\n\s*\n|\n\s*\[|\n#|\Z)", text, re.S)
    return " ".join(" ".join(parts).split())


def glued(part: list[tuple[str, int]]) -> str:
    """Trade off = tradeoff, and in a long word cancelled = canceled."""
    s = "".join(x[0] for x in part)
    return re.sub(r"(.)\1", r"\1", s) if len(s) > 6 else s


def compare(script: list[str], heard: list[str]):
    """Differences as (script words, heard words), and for each script word the index of the word heard for it."""
    a, b = tokens(script), tokens(heard)
    diffs, where = [], {}
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [x[0] for x in a], [x[0] for x in b], False).get_opcodes():
        same = op == "equal" or glued(a[i1:i2]) == glued(b[j1:j2])
        if not same:
            word = lambda t, ws, lo, hi: " ".join(ws[k] for k in sorted({x[1] for x in t[lo:hi]}))
            diffs.append((word(a, script, i1, i2), word(b, heard, j1, j2)))
            continue
        for k in range(i1, i2):
            j = j1 + (k - i1 if op == "equal" else min(k - i1, j2 - j1 - 1))
            where.setdefault(a[k][1], []).append(b[j][1])
    return diffs, where


def heard_words(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    data = data["words"] if isinstance(data, dict) else data
    return [w for w in data if w.get("type", "word") == "word" and str(w.get("text", "")).strip()]


def pace(words: list[dict]) -> float:
    return len(words) / max(0.1, words[-1]["end"] - words[0]["start"])


# ── the other Shorts ──────────────────────────────────────────────────────────
def number(folder: Path) -> int | None:
    m = re.match(r"(\d+)-", folder.name)
    return int(m[1]) if m else None


def earlier(folder: Path, last: int) -> list[Path]:
    """The folders of the Shorts before this one, the newest first."""
    me = number(folder)
    every = sorted((d for d in folder.parent.iterdir() if d.is_dir() and number(d) is not None), key=number, reverse=True)
    return [d for d in every if d != folder and (me is None or number(d) < me)][:last]


def slug(folder: Path) -> str: return re.sub(r"^\d+-", "", folder.name)


def spec_of(folder: Path) -> dict | None:
    f = folder / f"{slug(folder)}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


# ── voice ─────────────────────────────────────────────────────────────────────
def loudness(audio: Path) -> dict | None:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(audio), "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr)
    return {k: float(v) for k, v in json.loads(m[0]).items() if re.fullmatch(r"-?[\d.]+", v)} if r.returncode == 0 and m else None


def length(audio: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(audio)],
                                capture_output=True, text=True, check=True).stdout)


def cmd_voice(a, r: Report) -> None:
    script = spoken(a.script).split()
    if not script: return r.open(f"no [VOICEOVER] text in {a.script.name}")
    if a.spec and json.loads(a.spec.read_text(encoding="utf-8")).get("text", "").split() != script:
        r.fail("the text in the spec is not the approved script, word for word")
    if "align" in a.transcript.name:
        return r.open(f"{a.transcript.name} looks like an alignment of the script, which always matches. Use a speech-to-text transcript")
    if a.transcript.suffix != ".json": heard, timed = a.transcript.read_text(encoding="utf-8").split(), None
    else: timed = heard_words(a.transcript); heard = [w["text"] for w in timed]
    if not heard: return r.open("the transcript is empty")

    diffs, where = compare(script, heard)
    for s, h in diffs:
        r.fail(f'script "{s}", heard "{h}"' if s and h else f'missing in the take: "{s}"' if s else f'not in the script: "{h}"')
    if not diffs: r.ok(f"all {len(script)} words were heard as written")

    if timed is None: r.open("the transcript has no times, so pauses and pace are not checked")
    else:
        ends = {max(v): script[k] for k, v in where.items()}          # index heard -> the script word that ends there
        for i in range(len(timed) - 1):
            gap, word = timed[i + 1]["start"] - timed[i]["end"], ends.get(i, timed[i]["text"])
            stop = bool(re.search(r"[.!?,;:]$", word))
            if gap > (PAUSE_STOP if stop else PAUSE_IN):
                (r.note if stop else r.fail)(f'{gap:.1f} s of silence after "{word}" at {timed[i]["end"]:.1f} s')
        mine, others = pace(timed), []
        for d in earlier(a.script.resolve().parent, 5):
            f = d / f"{slug(d)}.words.json"
            if f.exists(): others.append((pace(heard_words(f)), d.name[:2]))
        said = f"pace {mine:.2f} words a second" + (", the last ones " + ", ".join(f"#{n} {p:.2f}" for p, n in others) if others else "")
        usual = sorted(p for p, _ in others)[len(others) // 2] if others else mine
        (r.note if abs(mine / usual - 1) > 0.15 else r.ok)(said)

    if not a.audio: r.open("no --audio, so length and loudness are not checked")
    else:
        total = length(a.audio)
        (r.ok if LENGTH[0] <= total <= LENGTH[1] + 1 else r.note)(f"{total:.1f} s long (planned {LENGTH[0]} to {LENGTH[1]})")
        if timed and total - timed[-1]["end"] < 0.1: r.note("the audio stops on the last word: check that it isn't cut off")
        lo = loudness(a.audio)
        if not lo: r.open("ffmpeg gave no loudness")
        else:
            good = abs(lo["input_i"] - LUFS) <= LUFS_TOL and lo["input_tp"] <= PEAK
            text = f"loudness {lo['input_i']:.1f} LUFS, peak {lo['input_tp']:.1f} dB (goal {LUFS} +/- {LUFS_TOL}, peak under {PEAK:.0f})"
            if good: r.ok(text)
            elif a.final: r.fail(text)
            else: r.note(text + "; the sound step sets it")

    if a.timings:
        if diffs or timed is None: r.note(f"{a.timings.name} not written: first the words must match")
        else:
            rows = [{"text": w, "start": timed[min(where[i])]["start"], "end": timed[max(where[i])]["end"]} for i, w in enumerate(script) if i in where]
            if len(rows) != len(script): r.fail("a word in the script has no spoken form (a loose sign?), so its time is unknown")
            else: a.timings.write_text(json.dumps(rows, indent=1), encoding="utf-8"); r.ok(f"wrote {a.timings.name}")


# ── same ──────────────────────────────────────────────────────────────────────
GLUE = set("""a an the of to from in on at for with and or but it its is are was were can cant that this by as if so your my our their they
we you not no every each any more than then when what which who how where one two three still before after until while never only both be
been do does dont has have had will would i there these those into out up down about same""".split())
OVERLAYS = "bigs rows bars logs tags checklists grids groups notes meters dividers".split()


def skeleton(text: str) -> list[str]:
    return [w if w in GLUE else "." if w in ".?!" else "_" for w in re.findall(r"[\w.%-]*\w%?|[.?!]", text.lower().replace("'", ""))]


def subject(text: str) -> set[str]:
    return {w.rstrip("s") for w in re.findall(r"[a-z][a-z-]{3,}", text.lower()) if w not in GLUE}


def picture(spec: dict) -> Counter:
    """Where things sit, in steps of 40 px, without a single word or time."""
    q, c = (lambda o, *k: tuple(round((o.get(x) or 0) / 40) for x in k)), Counter()
    for st in spec.get("states", []):
        for n in st.get("nodes", {}).values(): c[("card",) + q(n, "x", "y", "w")] += 1
    for k in OVERLAYS:
        for o in spec.get(k, []): c[(k,) + q(o, "x", "y", "w")] += 1
    return c


def overlap(a: Counter, b: Counter) -> float:
    return sum((a & b).values()) / max(1, sum((a | b).values()))


def look(spec: dict | None) -> str | None:
    lk = (spec or {}).get("look")
    return lk.get("preset") if isinstance(lk, dict) else lk


def thumb(folder: Path) -> int | None:
    f = folder / f"{slug(folder)}-thumb.png"
    if not f.exists(): return None
    from PIL import Image
    im = Image.open(f).convert("L").resize((9, 8))
    px = [im.getpixel((x, y)) for y in range(8) for x in range(9)]
    return sum((px[y * 9 + x] > px[y * 9 + x + 1]) << (y * 8 + x) for y in range(8) for x in range(8))


def title(folder: Path) -> str | None:
    f = folder / f"{slug(folder)}.upload.md"
    m = re.search(r"^## Title\s*\n+```\w*\n(.+?)\n```", f.read_text(encoding="utf-8"), re.M | re.S) if f.exists() else None
    return m[1].strip() if m else None


def shape(t: str) -> str:
    return " + ".join(n for n, p in (("question", r"\?"), ("number", r"\d"), ("your", r"\byour?\b"), ("colon", r":"), ("two sentences", r"[.!?] \w"),
                                     ("why or how", r"^(why|how)\b"), ("can or may", r"\b(can|may)\b")) if re.search(p, t, re.I)) or "plain statement"


def cmd_same(a, r: Report) -> None:
    folder, text = a.file.resolve().parent, spoken(a.file)
    if not text: return r.open(f"no [VOICEOVER] text in {a.file.name}")
    mine = json.loads(a.file.read_text(encoding="utf-8")) if a.file.suffix == ".json" else spec_of(folder)
    n = len(text.split())
    (r.ok if n <= MAX_WORDS else r.fail)(f"{n} spoken words (at most {MAX_WORDS})")
    old = [(d, s) for d in earlier(folder, a.last) if (s := spec_of(d))]
    if not old: return r.open("no earlier Short to compare with")

    def weigh(name, limits, scores, less=False):
        scores = [s for s in scores if s[0] is not None]
        if not scores: return r.note(f"{name}: nothing to compare yet")
        v, d = (min if less else max)(scores, key=lambda s: s[0])
        over = lambda x: v <= x if less else v >= x
        said = f"{name}: closest is {d.name}, " + (f"{v} of 64 parts differ" if less else f"{v:.0%} the same")
        (r.fail if over(limits[1]) else r.note if over(limits[0]) else r.ok)(said)

    weigh("sentences without their nouns", SENTENCES,
          [(difflib.SequenceMatcher(None, skeleton(text), skeleton(s["text"]), False).ratio(), d) for d, s in old])
    mine_s = subject(text)
    weigh("subject", SUBJECT, [(len(mine_s & o) / max(1, min(len(mine_s), len(o))), d) for d, s in old for o in [subject(s["text"])]])
    if mine:
        weigh("picture without its labels", PICTURE, [(overlap(picture(mine), picture(s)), d) for d, s in old])
        if look(mine) and look(mine) == look(old[0][1]): r.fail(f"same look as the Short before it ({look(mine)})")
    else: r.note("no spec yet: picture and look are not compared")
    if (t := thumb(folder)) is not None:
        weigh("thumbnail", THUMB, [(bin(t ^ o).count("1") if o is not None else None, d) for d, _ in old for o in [thumb(d)]], less=True)
    if (t := title(folder)):
        alike = [d.name for d, _ in old[:5] if (o := title(d)) and shape(o) == shape(t)]
        (r.note if len(alike) >= 2 else r.ok)(f"title pattern: {shape(t)}; {len(alike)} of the last 5 have the same")


# ── frames ────────────────────────────────────────────────────────────────────
def still_parts(video: Path, bottom: int) -> list[tuple[float, float]]:
    """Stretches in which the picture between the top bar and the captions doesn't move."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-an", "-vf",
                        f"crop=1080:{bottom - 262}:0:262,freezedetect=n=0.0005:d={STILL}", "-f", "null", "-"], capture_output=True, text=True)
    if r.returncode: raise RuntimeError("ffmpeg could not read the video")
    starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", r.stderr)]
    return list(zip(starts, ends + [length(video)] * (len(starts) - len(ends))))


def cmd_frames(a, r: Report) -> None:
    render = [sys.executable, str(HERE / "render_short.py"), str(a.spec), "--props"] + (["--no-lint"] if a.no_lint else [])
    p = subprocess.run(render, capture_output=True, text=True)
    if p.returncode:
        return r.fail("the layout check or the spec failed:\n" + p.stderr.strip()) if "Layout check failed" in p.stderr else r.open(p.stderr.strip()[-600:])
    props, public = p.stdout.split("\n")[:2]
    sys.path.insert(0, str(HERE))
    from render_short import playwright_shell
    m = subprocess.run(["node", str(HERE / "measure.mjs"), props, public, playwright_shell() or ""], capture_output=True, text=True, cwd=HERE.parent)
    frames = [json.loads(x) for x in m.stdout.splitlines() if x.startswith("{")]
    if m.returncode or not frames: r.open("the frames could not be measured: " + m.stderr.strip()[-400:])
    else:
        seen: dict[tuple, dict] = {}
        for f in {x["frame"]: x for x in frames}.values():
            for kind, text, *rest in f["found"]:
                key = (kind, text) + ((rest[-1],) if kind != "safe" else ())
                s = seen.setdefault(key, {"at": set(), "px": 0})
                s["at"].add(f["frame"] // 30)
                if kind != "cover": s["px"] = max(s["px"], int(rest[0]))
        words = {"safe": "is outside the safe area", "box": "leaves its box", "cover": "and"}
        for (kind, text, *rest), s in sorted(seen.items(), key=lambda x: min(x[1]["at"])):
            at = sorted(s["at"])
            tail = f'"{rest[0]}" cover each other' if kind == "cover" else f'{words[kind]}{f" ({rest[0]})" if rest else ""} by {s["px"]} px'
            said = f'{at[0]} s: "{text[:50]}" ' + (f"and {tail}" if kind == "cover" else tail) + (f", in {len(at)} of the frames" if len(at) > 1 else "")
            # Seen once only: it may be a card on its way to its place.
            (r.fail if len(at) > 1 or at == [0] else r.note)(said)
        if not seen: r.ok(f"{len(frames)} frames: every text is inside its box and the safe area")

    video = a.spec.with_suffix(".mp4")
    if not video.exists(): return r.note("no video yet: still stretches are not checked")
    if video.stat().st_mtime < a.spec.stat().st_mtime: r.note("the video is older than the spec")
    bottom = (json.loads(Path(props).read_text(encoding="utf-8")).get("look") or {}).get("caption", {}).get("y", 1330) - 12
    parts = still_parts(video, bottom)
    for s, e in parts: r.fail(f"nothing but the captions moves from {s:.1f} to {e:.1f} s")
    if not parts: r.ok(f"no stretch of {STILL:.0f} s without a change")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("voice")
    for n, need in (("script", True), ("transcript", True), ("audio", False), ("spec", False), ("timings", False)): v.add_argument(f"--{n}", type=Path, required=need)
    v.add_argument("--final", action="store_true")
    s = sub.add_parser("same"); s.add_argument("file", type=Path); s.add_argument("--last", type=int, default=10)
    f = sub.add_parser("frames"); f.add_argument("spec", type=Path); f.add_argument("--no-lint", action="store_true")
    a, r = p.parse_args(), Report()
    try: {"voice": cmd_voice, "same": cmd_same, "frames": cmd_frames}[a.cmd](a, r)
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.CalledProcessError) as e: r.open(f"{type(e).__name__}: {e}")
    print(("PASS", "FAIL", "COULD NOT CHECK")[r.code])
    return r.code


if __name__ == "__main__":
    sys.exit(main())
