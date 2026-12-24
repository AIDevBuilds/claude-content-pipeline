#!/usr/bin/env python3
"""Tests for scripts/pipeline/lessons.py: from a proposal to a changed rule, on made-up files. Run with:  python3 tests/scripts/test_lessons.py"""
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[2] / ".claude" / "hooks"
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "scripts/pipeline")]
import approve as A  # noqa: E402
import lessons as L  # noqa: E402
from approval_gate import decide  # noqa: E402

bad = n = 0
LATER = (A.now().date() + dt.timedelta(days=20)).isoformat()
BOOK = ("# Lessons\n\nIntro.\n\n## 2026-12-16\n- **Targets came from hope.** It got 16 against 40.\n  Rule: use the last results.\n- Second one here.\n\n"
        "## 2026-11-01 (process)\n- Old and covered.\n")
RULES = "# Steps\n\n| 1 | Write it | Writer |\n| 2 | Hand over.\n  Stop | Lead |\n\nEnd.\n"
GOOD = f"""Lesson: Targets came from hope
File: steps.md
Now: "| 2 | Hand over. Stop | Lead |"
New: "| 2 | Set the target. Hand over.
      Stop | Lead |"
Why: article 6 (16 against 40)
Fix level: 4, a target can't be forced by a script
Proof: run the target command for articles
Check on: {LATER}, articles that meet their target
"""


def ok(name, cond, out=""):
    global bad, n
    n += 1
    if not cond: bad += 1; print("FAILED:", name, out)


def no(f, *a):
    try: f(*a)
    except A.Refused as e: return str(e)
    return ""


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp); (root / "knowledge/lessons-learned").mkdir(parents=True); (root / "team").mkdir()
    book, steps, chat = root / "knowledge/lessons-learned/content-lessons.md", root / "steps.md", root / "chat.jsonl"

    def fresh():
        book.write_text(BOOK); steps.write_text(RULES); (root / "r.json").write_text('{"a": 1}')
        for f in (root / A.FOLDER).glob("*.json"): f.unlink()

    def yes(rid, text="yes"):
        chat.write_text(json.dumps({"type": "user", "timestamp": A.stamp(A.now() + dt.timedelta(seconds=5)), "origin": {"kind": "human"}, "message": {"content": text}}) + "\n")
        return no(A.grant, root, rid, chat)

    fresh(); rec = L.ask(root, "article-target", GOOD)
    ok("asking changes nothing", book.read_text() == BOOK and steps.read_text() == RULES and rec["show"] == "one change in steps.md", rec["show"])
    ok("no change without the yes", "not approved" in no(L.apply, root, rec["id"]) and steps.read_text() == RULES)
    for t in ("no", "yes, but shorter", "change the wording", "should we?"): ok(f"not a yes: {t}", yes(rec["id"], t))
    ok("a yes that names the change", not yes(rec["id"], "yes, make the change"), yes(rec["id"], "yes, make the change"))
    L.apply(root, rec["id"]); s = steps.read_text()
    ok("exactly the approved text, across a line break", "| 2 | Set the target. Hand over.\nStop | Lead |\n\nEnd." in s and "| 1 | Write it" in s, s)
    ok("the lesson is off the list, the others stay", "hope" not in book.read_text() and "last results" not in book.read_text() and "- Second one here." in book.read_text() and "## 2026-12-16" in book.read_text())
    kept = next(r for r in A.load(root)); ok("and kept in the record, with the owner's words", "use the last results" in kept["content"]["items"][0]["Lesson text"] and kept["said"] == "yes, make the change")
    ok("not twice", no(L.apply, root, rec["id"]) and "already" in no(L.ask, root, "article-target", GOOD.replace("Lesson: Targets came from hope\n", "").replace('Now: "| 2 | Hand over. Stop | Lead |"', 'Now: "End."')))
    ok("the proof is asked for", "proof still open" in "\n".join(L.status(root)[1]))
    L.mark(root, rec["id"], "proved", "ran it"); ok("proof given", "proof still open" not in "\n".join(L.status(root)[1]))
    ok("judged too early", "too early" in no(L.mark, root, rec["id"], "worked", "2 of 2"))
    kept = next(r for r in A.load(root)); kept["check_on"] = "2026-01-01"; A.save(root, kept)
    code, out = L.status(root); ok("due after its date", code == 1 and "due, did it work? articles that meet" in "\n".join(out), out)
    L.mark(root, rec["id"], "can't tell", "1 piece"); ok("can't tell: asked again in 14 days", "due, did it work" not in "\n".join(L.status(root)[1]) and next(iter(A.load(root)))["result"] is None)

    fresh(); rec = L.ask(root, "x", GOOD); yes(rec["id"]); steps.write_text(RULES.replace("Hand over", "Hand it over"))
    ok("the file changed since the yes: nothing is written", "0 times" in no(L.apply, root, rec["id"]) and book.read_text() == BOOK)

    fresh(); rec = L.ask(root, "x", GOOD); L.mark(root, rec["id"], "declined", "not now"); out = "\n".join(L.status(root)[1])
    ok("declined: nothing changes, nobody is asked again, no yes counts any more", "waits for" not in out and "came from hope" in out and yes(rec["id"]) and steps.read_text() == RULES, out)
    fresh()
    def wrong(name, has, text): ok(name, has in no(L.ask, root, "x", text), no(L.ask, root, "x", text))
    wrong("text that isn't there", "0 times", GOOD.replace("Hand over. Stop", "Hand off"))
    (root / "twice.md").write_text("| 1\n| 1\n")
    wrong("text that is there twice", "2 times", GOOD.replace('Now: "| 2 | Hand over. Stop | Lead |"', 'Now: "| 1"').replace("steps.md", "twice.md"))
    wrong("no such lesson", "no lessons", GOOD.replace("came from hope", "came from luck"))
    wrong("no evidence", "missing in the proposal: Why", GOOD.replace("Why: article 6 (16 against 40)\n", ""))
    wrong("checked too soon", "14 days", GOOD.replace(LATER, A.now().date().isoformat()))
    wrong("a rule that is too long", "two lines longer", GOOD.replace("Set the target.", "a\nb\nc\nd"))
    wrong("two changes at once", "one rule change", GOOD + "\n" + GOOD.replace("Lesson: Targets came from hope\n", ""))
    wrong("a file outside the repo", "no text file", GOOD.replace("steps.md", "../steps.md"))
    wrong("a broken settings file", "broken", GOOD.replace("steps.md", "r.json").replace('Now: "| 2 | Hand over. Stop | Lead |"', 'Now: 1}'))
    wrong("covered by a rule that isn't there", "0 times", 'Lesson: Old and covered\nCovered by: steps.md, "Never do it"')

    fresh(); rec = L.ask(root, "tidy", 'Lesson: Old and covered\nCovered by: steps.md, "Write it"\n\nLesson: Second one\nDrop: happened once\n'); yes(rec["id"]); L.apply(root, rec["id"])
    ok("tidy up: two lessons go, no rule changes, empty heading goes", steps.read_text() == RULES and "Second" not in book.read_text() and "2026-11-01" not in book.read_text() and "hope" in book.read_text(), book.read_text())
    fresh(); rec = L.ask(root, "check", GOOD.replace('Now: "| 2 | Hand over. Stop | Lead |"\n', "").replace('New: "| 2 | Set the target. Hand over.\n      Stop | Lead |"', "Build: a check").replace("level: 4", "level: 2")); yes(rec["id"])
    ok("code needs its test result first", "--proof" in no(L.apply, root, rec["id"]) and not no(L.apply, root, rec["id"], "fails on the old text, passes on 5 good ones"))
    book.write_text("## 2026-01-01\n" + "- a\n" * 11); out = "\n".join(L.status(root)[1]); ok("a list that grows is reported", "11 open lessons, 10 at most" in out and "older than 28" in out, out)
    ok("agents can't make rules", decide({"tool_name": "Bash", "agent_id": "a", "agent_type": "writer", "tool_input": {"command": "python3 scripts/pipeline/lessons.py apply rule-x"}}, root))

print(f"{n - bad}/{n} passed"); sys.exit(bool(bad))
