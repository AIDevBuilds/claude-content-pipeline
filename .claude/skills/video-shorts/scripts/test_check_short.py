#!/usr/bin/env python3
"""Tests for check_short.py: planted faults must fail, clean files must pass. No network.
The frames part needs the skill's node_modules; without them it says so and is skipped."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL, CHECK = HERE.parent, HERE / "check_short.py"
bad = total = 0


def ok(name, cond, out=""):
    global bad, total
    total += 1
    if not cond: bad += 1; print(f"FAILED: {name}\n{out}")


def run(*args):
    r = subprocess.run([sys.executable, "-B", str(CHECK), *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


TEXT = ("Your retry policy can take the database down. Three tries at five layers make 243 calls, not 15. "
        "At 99.9% uptime nobody notices the tradeoff. A cancelled order isn't retried. Retry at one layer only.")
PARTS = TEXT.split(" At ")
SCRIPT = f"# Short\n\n## Script\n[VOICEOVER]: {PARTS[0]}\n[ON SCREEN]: a chain\n\n[VOICEOVER]: At {PARTS[1]}\n[ON SCREEN]: one layer\n\n## Words\n40\n"
HEARD = TEXT.replace("243", "two hundred and forty-three").replace("15", "fifteen").replace("99.9%", "ninety-nine point nine percent") \
            .replace("tradeoff", "trade-off").replace("cancelled", "canceled").replace("nobody notices", "nobody, notices")


def transcript(words, at=None, gap=0.0):
    t, out = 0.0, []
    for i, w in enumerate(words.split()):
        if i == at: t += gap
        out += [{"text": w, "start": round(t, 2), "end": round(t + 0.3, 2), "type": "word"}, {"text": " ", "type": "spacing", "start": t, "end": t}]
        t += 0.36
    return {"words": out}


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    me = root / "active/short-retry"; me.mkdir(parents=True)
    script = me / "retry.script.md"; script.write_text(SCRIPT)
    take = me / "take1.transcript.words.json"

    def voice(words, *more, at=None, gap=0.0, name=take):
        name.write_text(json.dumps(transcript(words, at, gap)))
        return run("voice", "--script", script, "--transcript", name, *more)

    audio, quiet = me / "a.wav", me / "q.wav"
    for f, vol in ((audio, "-12dB"), (quiet, "-30dB")):
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"sine=frequency=1000:duration=32,volume={vol}", "-ar", "48000", str(f)], check=True)
    # set the loud one to the goal, whatever ffmpeg's sine level is
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(audio), "-af", "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    level = float(re.search(r'"input_i" : "([-\d.]+)"', m)[1])
    fixed = me / "f.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(audio), "-af", f"volume={-15 - level}dB", str(fixed)], check=True)

    rc, out = voice(HEARD, "--audio", fixed, "--final")
    ok("numbers, hyphens and spellings that sound the same pass", rc == 0, out)
    rc, out = voice(HEARD.replace("only", ""), "--audio", fixed)
    ok("a dropped word fails", rc == 1 and 'missing in the take: "only' in out, out)
    rc, out = voice(HEARD.replace("layers", "players"), "--audio", fixed)
    ok("a wrong word fails", rc == 1 and '"layers"' in out and '"players"' in out, out)
    rc, out = voice(HEARD.replace("isn't", "is"), "--audio", fixed)
    ok("a lost negation fails", rc == 1, out)
    rc, out = voice(HEARD.replace("forty-three", "forty-two"), "--audio", fixed)
    ok("a wrong number fails", rc == 1, out)
    rc, out = voice(HEARD + " Subscribe now.", "--audio", fixed)
    ok("added words fail", rc == 1 and "not in the script" in out, out)
    rc, out = voice(HEARD, "--audio", fixed, at=3, gap=1.2)
    ok("a long pause inside a sentence fails", rc == 1 and "silence" in out, out)
    n = HEARD.split().index("Three")
    rc, out = voice(HEARD, "--audio", fixed, at=n, gap=1.0)
    ok("the same pause after a full stop passes", rc == 0, out)
    rc, out = voice(HEARD, "--audio", quiet, "--final")
    ok("a finished track that is too quiet fails", rc == 1 and "loudness" in out, out)
    rc, out = voice(HEARD, "--audio", quiet)
    ok("before the sound step that is only a note", rc == 0 and "NOTE: loudness" in out, out)
    rc, out = voice(HEARD, "--audio", fixed, name=me / "take1.align.json")
    ok("an alignment is refused", rc == 2 and "alignment" in out, out)
    rc, out = voice(HEARD)
    ok("no audio is not a pass", rc == 2, out)
    (me / "t.txt").write_text(HEARD)
    rc, out = run("voice", "--script", script, "--transcript", me / "t.txt", "--audio", fixed)
    ok("a transcript without times is not a pass", rc == 2, out)

    times = me / "retry.words.json"
    voice(HEARD, "--audio", fixed, "--timings", times)
    rows = json.loads(times.read_text())
    ok("word times keep the script's own words", [r["text"] for r in rows] == TEXT.split(), str(rows[:4]))
    big = next(r for r in rows if r["text"] == "243")
    ok("a number takes the time of all its spoken words", big["end"] - big["start"] > 0.9, str(big))
    ok("the times never run backwards", all(a["end"] <= b["start"] for a, b in zip(rows, rows[1:])))
    times.unlink()
    voice(HEARD.replace("only", ""), "--audio", fixed, "--timings", times)
    ok("no word times from a faulty take", not times.exists())
    spec = me / "x.json"; spec.write_text(json.dumps({"text": TEXT.replace("Three", "Four")}))
    rc, out = voice(HEARD, "--audio", fixed, "--spec", spec)
    ok("a spec with changed words fails", rc == 1 and "approved script" in out, out)
    spec.unlink()

    # ── same ──
    old = json.loads((SKILL / "examples/looks/08-number.json").read_text())
    old["text"] = TEXT
    d = root / "published/shorts/2026-12-11-old"; d.mkdir(parents=True); (d / "old.json").write_text(json.dumps(old))
    copy = json.loads(json.dumps(old))
    copy["text"] = (TEXT.replace("retry policy", "cache rule").replace("database", "gateway").replace("tries", "reads").replace("layers", "pages")
                    .replace("uptime", "freshness").replace("order", "session").replace("calls", "misses").replace("layer", "page").replace("Retry", "Cache"))
    for n_ in copy["nodes"].values(): n_["label"] = "New"
    copy["headers"] = [{"at": 0, "title": "Another title."}]
    (me / "retry.json").write_text(json.dumps(copy))
    rc, out = run("same", me / "retry.json")
    ok("an old Short with new labels fails on the picture", rc == 1 and "FAIL: picture" in out, out)
    ok("and on the sentences", "FAIL: sentences" in out, out)
    ok("and on the look", "FAIL: same look" in out, out)
    new = json.loads((SKILL / "examples/looks/03-monitor.json").read_text())
    new["text"] = ("Every index you add makes writes slower. A table with nine of them pays nine times on each insert, and most are never read. "
                   "Ask the statistics view which ones nobody used this month, then drop those first.")
    (me / "retry.json").write_text(json.dumps(new))
    rc, out = run("same", me / "retry.json")
    ok("a different Short passes", rc == 0, out)
    new["text"] = " ".join(["word"] * 111); (me / "retry.json").write_text(json.dumps(new))
    ok("more than 110 words fails", run("same", me / "retry.json")[0] == 1)
    ok("nothing to compare with is not a pass", run("same", d / "old.json")[0] == 2)

    # ── a Short in the new layout, next to an old flat one ──
    lay = root / "active/short-layout"
    for s in ("drafts", "working-files"): (lay / s).mkdir(parents=True)
    (lay / "working-files/layout.json").write_text(json.dumps(copy)); (lay / "drafts/layout.script.md").write_text(SCRIPT)
    rc, out = run("same", lay / "working-files/layout.json")
    ok("a spec in working-files/ is compared with the flat ones", rc == 1 and "FAIL: picture" in out, out)
    rc, out = run("same", lay / "drafts/layout.script.md")
    ok("a script in drafts/ finds its spec in working-files/", rc == 1 and "FAIL: picture" in out, out)
    shutil.rmtree(lay)

    # ── frames ──
    ok("the template has nothing random in it", not re.search(r"Math\.random|Date\.now", "".join(f.read_text() for f in (SKILL / "src").glob("*.ts*"))))
    if not (SKILL / "node_modules/@remotion/renderer").exists() or not (HERE.parents[3] / "config.json").exists() or not shutil.which("node"):
        print("skipped: frames (no node_modules or no config.json)")
    else:
        glow = json.loads((SKILL / "examples/looks/09-glowflow.json").read_text())
        f = root / "glow.json"; f.write_text(json.dumps(glow))
        rc, out = run("frames", f)
        ok("a clean look passes", rc == 0, out)
        glow["nodes"]["w"]["sub"] = "UPDATE orders"; f.write_text(json.dumps(glow))
        rc, out = run("frames", f)
        ok("a status label over the card's edge fails", rc == 1 and "commit OK" in out, out)
        hub = json.loads((SKILL / "examples/looks/10-hubapp.json").read_text())
        hub["nodes"]["hub"]["label"] = "GET order/42"; f.write_text(json.dumps(hub))
        rc, out = run("frames", f)
        ok("a centre label wider than its card fails", rc == 1 and "GET order/42" in out, out)

print(f"{total - bad}/{total} passed")
sys.exit(bool(bad))
