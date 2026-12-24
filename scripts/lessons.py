#!/usr/bin/env python3
"""How a lesson becomes a rule, so that <contentDir>/tracking/lessons.md stays a short list of open points and not a second rule book.

    python3 scripts/lessons.py list                              open lessons, changes made, what is due. Exit 1: something to look at
    python3 scripts/lessons.py ask article-target proposal.txt   checks the proposal and writes down what the owner is asked
    python3 scripts/lessons.py apply rule-article-target         after the owner's yes: makes exactly that change, takes the lesson off the list
    python3 scripts/lessons.py mark rule-article-target proved --note "what was run, what came out"
    python3 scripts/lessons.py mark rule-article-target declined --note "the owner's reason"      the lesson stays open
    python3 scripts/lessons.py mark rule-article-target worked | "didn't work" | "can't tell" --note "the numbers"

A proposal is one or more blocks with an empty line between them, in one of these shapes. A value may go on over several lines.

    Lesson: the first words of the lesson in lessons.md (leave out if there is none)
    File: path                      the one place the rule belongs
    Now: "the exact text"           to add a line, quote the one before it and repeat it in New
    New: "the exact text"           at most two lines longer
    Why: the pieces or corrections behind it
    Fix level: 1 impossible, 2 script check, 3 reviewer, 4 a line in a file
    Proof: the past text it must catch, or the test set to run
    Check on: 2026-01-07, and the number that shows it worked      14 days from today or later

    With code to write, "Build: what will be built" stands in place of Now and New; `apply` then needs --proof "<test and result>".
    Lesson: ... / Covered by: path, "the exact text"               the rule is there already
    Lesson: ... / Drop: why                                        no longer true, or it happened once

The yes comes from scripts/approve.py, which reads it from what the owner typed. A lesson taken off the list stays in the approval record.
Only the chat runs this; agents propose.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import approve  # noqa: E402
from approve import Refused, load, now, save, stamp, valid, when  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
OPEN, OLD, WAIT = 10, 28, 14  # lessons on the list, days on the list, days until a change is judged
FIELDS = "Lesson|File|Now|New|Build|Why|Against|Fix level|Proof|Check on|Covered by|Drop"


def lessons_file(root: Path) -> Path:
    cfg = root / "config.json"
    out = json.loads(cfg.read_text(encoding="utf-8")).get("output", {}) if cfg.is_file() else {}
    return root / out.get("contentDir", "content") / "tracking" / "lessons.md"


def read_lessons(text: str) -> list[dict]:
    """Every "- " entry under a "## <date>" heading, with the lines it fills."""
    out, date = [], None
    for i, line in enumerate(text.split("\n")):
        if m := re.match(r"## (\d{4}-\d\d-\d\d)", line): date = m[1]
        elif line.startswith("#"): date = None
        elif line.startswith("- ") and date: out.append({"date": date, "text": line[2:], "lines": [i]})
        elif line.startswith("  ") and line.strip() and out and out[-1]["lines"][-1] == i - 1:
            out[-1]["text"] += " " + line.strip(); out[-1]["lines"].append(i)
    return out


def find_lesson(text: str, start: str) -> dict:
    words = lambda s: " ".join(re.sub(r"[*`]", "", s).lower().split())
    hits = [e for e in read_lessons(text) if words(e["text"]).startswith(words(start).rstrip(". "))]
    if len(hits) != 1: raise Refused(f"{len(hits) or 'no'} lessons start with {start[:60]!r}")
    return hits[0]


def parse(text: str) -> list[dict]:
    items = []
    for block in re.split(r"\n[ \t]*\n", text.strip()):
        item, key = {}, None
        for line in block.split("\n"):
            m = re.match(rf"\s*({FIELDS}):[ \t]*(.*)$", line)
            if m and m[1] not in item: key = m[1]; item[key] = [m[2]]
            elif key: item[key].append(line)
            elif line.strip(): raise Refused(f"not a field: {line.strip()[:60]!r}")
        for k, v in item.items():
            pad = min((len(l) - len(l.lstrip()) for l in v[1:] if l.strip()), default=0)
            s = "\n".join([v[0], *(l[pad:] for l in v[1:])]).strip()
            item[k] = s[1:-1] if len(s) > 1 and s[0] == s[-1] == '"' else s
        items.append(item)
    return items


def target(root: Path, name: str) -> Path:
    f = (root / name).resolve()
    if not f.is_relative_to(root.resolve()) or f.suffix not in (".md", ".json", ".py", ".txt") or not f.is_file(): raise Refused(f"no text file {name} in this repo")
    if f.is_relative_to((root / approve.FOLDER).resolve()): raise Refused("approvals are not changed by hand")
    return f


def place(text: str, old: str, name: str) -> tuple[int, int]:
    """Where the old text stands. Line breaks may differ, words may not."""
    hits = list(re.finditer(r"\s+".join(map(re.escape, old.split())), text)) if old.split() else []
    if len(hits) != 1: raise Refused(f"the text stands {len(hits)} times in {name}, it must be there once: {old[:70]!r}")
    return hits[0].span()


def plan(root: Path, items: list[dict]) -> dict[Path, str]:
    """The new content of every file, or Refused. Nothing is written here."""
    new, gone, book = {}, [], lessons_file(root)
    notes = book.read_text(encoding="utf-8") if book.is_file() else ""
    for it in items:
        if it.get("Lesson"): gone.append(find_lesson(notes, it["Lesson"]))
        if "New" in it:
            f = target(root, it["File"]); text = new.get(f) or f.read_text(encoding="utf-8")
            a, b = place(text, it["Now"], it["File"]); text = text[:a] + it["New"] + text[b:]
            try:
                if f.suffix == ".json": json.loads(text)
                if f.suffix == ".py": compile(text, f.name, "exec")
            except (ValueError, SyntaxError) as e: raise Refused(f"{it['File']} would be broken: {e}")
            new[f] = text
        elif "Covered by" in it:
            name, _, line = it["Covered by"].partition(","); f = target(root, name.strip())
            place(new.get(f) or f.read_text(encoding="utf-8"), line.strip().strip('"'), name)
    if gone:
        cut = {i for e in gone for i in e["lines"]}
        text = "\n".join(l for i, l in enumerate(notes.split("\n")) if i not in cut)
        new[book.resolve()] = re.sub(r"^## \d{4}-\d\d-\d\d[^\n]*\n\s*(?=^## |\Z)", "", text, flags=re.M).rstrip("\n") + "\n"
    return new


def check(items: list[dict], today: dt.date) -> None:
    if not items: raise Refused("the proposal is empty")
    for it in items:
        shape = [k for k in ("New", "Build", "Covered by", "Drop") if it.get(k)]
        if len(shape) != 1: raise Refused("each block needs exactly one of: New (with Now), Build, Covered by, Drop")
        if shape[0] in ("Covered by", "Drop"):
            if not it.get("Lesson"): raise Refused(f"{shape[0]} needs the lesson it is about")
            continue
        missing = [k for k in ("File", "Why", "Fix level", "Proof", "Check on", *(["Now"] if shape[0] == "New" else [])) if not it.get(k)]
        if missing: raise Refused(f"missing in the proposal: {', '.join(missing)}")
        if not re.match(r"[1-4]\b", it["Fix level"]): raise Refused("Fix level starts with 1, 2, 3 or 4")
        day = re.match(r"\d{4}-\d\d-\d\d", it["Check on"])
        if not day or dt.date.fromisoformat(day[0]) < today + dt.timedelta(days=WAIT): raise Refused(f"Check on starts with a date, {WAIT} days from today or later")
        if shape[0] == "New":
            if it["New"].split() == it["Now"].split(): raise Refused("New says the same as Now")
            if it["New"].count("\n") - it["Now"].count("\n") > 2: raise Refused("New is more than two lines longer. Shorten it, or put the detail where only some runs read it")
    if sum(bool(it.get("New") or it.get("Build")) for it in items) > 1: raise Refused("one rule change at a time, or nobody can tell which one worked")


def ask(root: Path, slug: str, proposal: str) -> dict:
    if not re.fullmatch(r"[a-z][a-z0-9]*(-[a-z0-9]+)*", slug): raise Refused("the name is lowercase words with hyphens")
    items = parse(proposal); check(items, now().date()); plan(root, items)
    rid = f"rule-{slug}"
    if any(r["id"] == rid and r["status"] == "applied" for r in load(root)): raise Refused(f"{rid} was made already, take another name")
    book = lessons_file(root)
    for it in items:
        if it.get("Lesson"): e = find_lesson(book.read_text(encoding="utf-8"), it["Lesson"]); it["Lesson text"] = f"{e['date']}: {e['text']}"
    kinds = [k for it in items for k in ("New", "Build", "Covered by", "Drop") if it.get(k)]
    change = next((it for it in items if it.get("New") or it.get("Build")), None)
    show = "; ".join(filter(None, [change and f"one change in {change['File']}", f"{len(kinds) - bool(change)} lesson(s) off the list" if len(kinds) > bool(change) else ""]))
    rec = {"id": rid, "kind": "rule", "folder": rid, "status": "asked", "asked_at": stamp(now()), "show": show, "content": {"items": items}}
    save(root, rec)
    return rec


def apply(root: Path, rid: str, proof: str | None = None) -> dict:
    rec = next((r for r in load(root) if r["id"] == rid and r["kind"] == "rule"), None)
    if not rec: raise Refused(f"nothing was asked under the name {rid}")
    if not valid(rec): raise Refused(f"{rid} is {rec['status']}, not approved by the owner" + (" (or older than 7 days)" if rec["status"] == "granted" else ""))
    items = rec["content"]["items"]
    if any(it.get("Build") for it in items) and not (proof or "").strip(): raise Refused('build and test it first, then: --proof "<test and result>"')
    for f, text in plan(root, items).items():
        tmp = f.with_name(f.name + ".tmp"); tmp.write_text(text, encoding="utf-8"); os.replace(tmp, f)
    change = next((it for it in items if it.get("New") or it.get("Build")), None)
    rec |= {"status": "applied", "applied_at": stamp(now()), "proof": proof, "result": None if change else "nothing to check"}
    if change: rec |= {"check_on": change["Check on"][:10], "needs_proof": not proof}
    save(root, rec)
    return rec


def mark(root: Path, rid: str, word: str, note: str) -> dict:
    if word == "declined":
        rec = next((r for r in load(root) if r["id"] == rid and r["kind"] == "rule" and r["status"] in ("asked", "granted")), None)
        if not rec or not note.strip(): raise Refused(f"no open question {rid}, or no --note with the owner's reason")
        save(root, rec := {**rec, "status": "declined", "result_note": note})
        return rec
    rec = next((r for r in load(root) if r["id"] == rid and r["status"] == "applied"), None)
    if not rec: raise Refused(f"no change {rid} was made")
    if not note.strip(): raise Refused("--note holds what was run or the numbers")
    if word == "proved": rec |= {"needs_proof": False, "proof": note}
    else:
        if now().date().isoformat() < rec.get("check_on", "9999"): raise Refused(f"too early, judge it on {rec.get('check_on', 'no date')}")
        rec |= {"result": None if word == "can't tell" else word, "result_note": note}
        if word == "can't tell": rec["check_on"] = (now().date() + dt.timedelta(days=WAIT)).isoformat()
    save(root, rec)
    return rec


def status(root: Path) -> tuple[int, list[str]]:
    today, look, out = now().date(), [], []
    book = lessons_file(root)
    if not book.is_file(): return 2, [f"could not check: no {book}"]
    lessons = read_lessons(book.read_text(encoding="utf-8"))
    age = lambda e: (today - dt.date.fromisoformat(e["date"])).days
    old = [e for e in lessons if age(e) > OLD]
    if len(lessons) > OPEN: look.append(f"{len(lessons)} open lessons, {OPEN} at most: make them rules, or drop them")
    if old: look.append(f"{len(old)} lesson(s) older than {OLD} days: decide")
    for r in (r for r in load(root) if r["kind"] == "rule"):
        change = next((it for it in r["content"]["items"] if it.get("New") or it.get("Build")), None)
        if r["status"] == "asked": look.append(f"{r['id']}: waits for the owner ({r['show']})")
        elif valid(r): look.append(f"{r['id']}: approved, not made yet")
        elif r["status"] == "applied" and change:
            if r.get("needs_proof"): look.append(f"{r['id']}: made, proof still open: {change['Proof']}")
            if not r["result"] and r["check_on"] <= today.isoformat(): look.append(f"{r['id']}: due, did it work? {change['Check on'][10:].strip(' ,')}")
            out.append(f"  {r['applied_at'][:10]} {r['id']}: {change['File']}, {r['result'] or 'check on ' + r['check_on']}")
            out.append(f"    should show in: {change['Check on'][10:].strip(' ,') or 'not stated'}")
    head = [f"LOOK  {x}" for x in look]
    return bool(look), [*head, "Changes made:", *(out or ["  none"]), "Open lessons:", *(f"  {e['date']} {e['text'][:100]}" for e in lessons)]


def main(argv=None, root: Path = REPO) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True); s.add_parser("list")
    q = s.add_parser("ask"); q.add_argument("name"); q.add_argument("proposal", type=Path)
    y = s.add_parser("apply"); y.add_argument("id"); y.add_argument("--proof")
    m = s.add_parser("mark"); m.add_argument("id"); m.add_argument("word", choices=["declined", "proved", "worked", "didn't work", "can't tell"]); m.add_argument("--note", required=True)
    a = p.parse_args(argv)
    try:
        if a.cmd == "list":
            code, lines = status(root); print("\n".join(lines)); return code
        if os.environ.get("FACTORY_RUN_ID"): raise Refused("an automatic run proposes; it can't ask, change or judge a rule")
        if a.cmd == "ask":
            rec = ask(root, a.name, a.proposal.read_text(encoding="utf-8"))
            print(f"Waiting for the owner: {rec['id']} ({rec['show']}).\nShow the old and the new text in the chat, ask, and end the turn. After the answer:\n"
                  f"  python3 scripts/approve.py grant {rec['id']} && python3 scripts/lessons.py apply {rec['id']}")
        elif a.cmd == "apply":
            rec = apply(root, a.id, a.proof); c = next((i for i in rec["content"]["items"] if i.get("Proof")), None)
            print(f"Made: {rec['id']} ({rec['show']})." + (f"\nNow the proof: {c['Proof']}\nThen: python3 scripts/lessons.py mark {rec['id']} proved --note \"...\"" if rec.get("needs_proof") else ""))
        else:
            mark(root, a.id, a.word, a.note); print(f"{a.id}: {a.word}")
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"REFUSED: {e}"); return 1
    return 0


if __name__ == "__main__": sys.exit(main())
