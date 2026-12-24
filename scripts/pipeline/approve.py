#!/usr/bin/env python3
"""The owner's word, recorded: no voice credits and no upload without it (G11).

    python3 scripts/pipeline/approve.py ask voice workspace/active/short-x/drafts/x.script.md
    python3 scripts/pipeline/approve.py ask upload workspace/active/short-x [--privacy public | --publish-at 2026-12-29T18:00]
    python3 scripts/pipeline/approve.py ask plan workspace/planning/month-plan-2027-01.md --hours 9.5
    python3 scripts/pipeline/approve.py grant short-x-voice
    python3 scripts/pipeline/approve.py plan [2027-01]      the approved month plan, if it is still the file that was approved
    python3 scripts/pipeline/approve.py list

1. `ask` writes down exactly what is waiting: the words to be spoken, or the video, thumbnail and upload text, with the
   time and who can see it. Run it, then put the question to the owner in the chat, and end the turn.
2. `grant`, after the answer, looks for the yes itself: in the session record that Claude Code writes, only in messages
   marked as typed by a person, only after the question. Nobody can hand it a quote. Background messages, other agents
   and automatic runs don't count, and neither does pasted text. If the answer isn't a clear yes, it refuses.
3. The approval holds for that content only. Change a word or a file, and it has to be asked again. It ends after 7 days;
   an upload uses it up, and a voice approval covers three takes.
   A month plan counts until its month is over.
   Changes to a rule are asked for with scripts/pipeline/lessons.py; the yes is recorded here in the same way.

.claude/hooks/approval_gate.py checks it before voice credits are spent, and the upload script before it sends anything.
This stops mistakes, not an attacker: someone who can run any command could still write the file.
Exit 0 done, 1 refused.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts/file-management"))
from piece_folder import find, home, match  # noqa: E402
FOLDER = Path("logs") / "approvals"
DAYS, TAKES = 7, 3

YES = r"yes|yep|yeah|ok|okay|sure|approved?|go ahead|do it|publish|upload|post it"
NAMED = {"upload": r"publish|upload|post it", "voice": r"approved?|voice|takes?|record", "rule": r"approved?|change it|make (?:the|this|that) (?:\w+ )?change",
         "plan": r"approved?|(?:use|start|take|follow) (?:it|the|this|that) (?:\w+ )?plan"}
NO = r"no|not|nope|never|don'?t|do not|can'?t|wait|hold|stop|later|cancel|instead|but|unless|change|fix|first|before"


class Refused(Exception):
    pass


def now() -> dt.datetime: return dt.datetime.now(dt.timezone.utc)
def stamp(t: dt.datetime) -> str: return t.isoformat(timespec="milliseconds").replace("+00:00", "Z")
def when(s: str) -> dt.datetime: return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def plain(text: str) -> str:
    """Words only matter: same line breaks, same quotes, no [pause] tags."""
    return " ".join(re.sub(r"\[[^\]]*\]", " ", text.replace("’", "'").replace("“", '"').replace("”", '"')).split())


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while part := f.read(1 << 20): h.update(part)
    return h.hexdigest()


def load(root: Path) -> list[dict]:
    out = []
    for f in sorted((root / FOLDER).glob("*.json")):
        out.append(json.loads(f.read_text(encoding="utf-8")))
    return out


def save(root: Path, rec: dict) -> Path:
    f = root / FOLDER / f"{rec['id']}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, f)
    return f


def valid(rec: dict) -> bool:
    return rec.get("status") == "granted" and now() - when(rec["granted_at"]) < dt.timedelta(days=DAYS)


# ── what is approved ──────────────────────────────────────────────────────────
def upload_content(package: Path, video: Path, thumbnail: Path | None, privacy: str, publish_at: str | None) -> dict:
    files = {"text": package, "video": video, **({"thumbnail": thumbnail} if thumbnail and thumbnail.exists() else {})}
    return {"files": {k: digest(p) for k, p in files.items()}, "privacy": privacy, "publish_at": publish_at}


def need_upload(root: Path, folder: Path, content: dict) -> dict:
    """The approval for exactly this upload, or Refused. Called by the upload script."""
    for rec in load(root):
        if rec["kind"] == "upload" and rec["folder"] == folder.name and valid(rec):
            if rec["content"] == content: return rec
            old, new = rec["content"], content
            diff = [k for k in new["files"] | old["files"] if new["files"].get(k) != old["files"].get(k)] + [k for k in ("privacy", "publish_at") if new[k] != old[k]]
            raise Refused(f"the owner approved something else: {', '.join(diff)} changed since. Ask again")
    raise Refused(f"no approval by the owner for uploading {folder.name}. Run: python3 scripts/pipeline/approve.py ask upload <folder>, then ask in the chat")


def used(root: Path, rec: dict, note: str) -> None:
    save(root, {**rec, "status": "used", "used_at": stamp(now()), "note": note})


def take(root: Path, prompt: str, count: int = 1) -> None:
    """Counts one voice take against an approval that holds these words, or raises Refused. Called by the hook."""
    words = plain(prompt)
    if not words: raise Refused("no text to speak")
    live = [r for r in load(root) if r["kind"] == "voice" and valid(r)]
    for rec in live:
        text = rec["content"]["text"]
        if f" {words} " not in f" {text} ": continue
        key = hashlib.sha256(words.encode()).hexdigest()[:16]
        takes = rec.setdefault("takes", {})
        spent = rec.get("characters", 0) + len(words) * count
        if takes.get(key, 0) + count > TAKES: raise Refused(f"{takes.get(key, 0)} of {TAKES} takes of this text are used. The owner decides what happens now")
        if spent > TAKES * len(text): raise Refused(f"this would go over {TAKES} times the approved script. The owner decides what happens now")
        takes[key], rec["characters"] = takes.get(key, 0) + count, spent
        save(root, rec)
        return
    raise Refused("these words are not in a script that the owner approved for voice" if live else
                  "no approval by the owner for spending voice credits. Run: python3 scripts/pipeline/approve.py ask voice <script>, then ask in the chat")


def month_plan(root: Path, month: str) -> Path:
    """The plan the daily work follows, or Refused: not approved, or edited since."""
    rec = next((r for r in load(root) if r["id"] == f"month-plan-{month}-plan"), None)
    if not rec or rec["status"] != "granted": raise Refused(f"no approved month plan for {month}")
    f = root / rec["content"]["file"]
    if not f.is_file() or digest(f) != rec["content"]["hash"]: raise Refused(f"{rec['content']['file']} was changed after the owner's yes. Ask again")
    return f


def voice_open(root: Path) -> bool:
    return any(r["kind"] == "voice" and valid(r) for r in load(root))


# ── the owner's answer ────────────────────────────────────────────────────────
def record_file(env=os.environ) -> Path:
    sid = env.get("CLAUDE_CODE_SESSION_ID", "")
    if not re.fullmatch(r"[\w-]{8,}", sid): raise Refused("no session id, so the owner's words can't be looked up. Run this from the chat")
    home = Path(env.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    hits = list(home.glob(f"*/{sid}.jsonl"))
    if len(hits) != 1: raise Refused("the record of this chat was not found")
    return hits[0]


def typed(record: Path, after: dt.datetime) -> list[tuple[str, str]]:
    """(time, text) of what a person typed after that moment, without pasted parts and editor notes."""
    out = []
    for line in record.open(encoding="utf-8", errors="replace"):
        if '"user"' not in line: continue
        try: d = json.loads(line)
        except json.JSONDecodeError: continue
        if d.get("type") != "user" or (d.get("origin") or {}).get("kind") != "human" or d.get("isMeta") or d.get("isSidechain") or d.get("isCompactSummary"): continue
        if not d.get("timestamp") or when(d["timestamp"]) <= after: continue
        c = d.get("message", {}).get("content", "")
        text = c if isinstance(c, str) else "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
        text = re.sub(r"<([\w-]+)[^>]*>.*?</\1>", " ", text, flags=re.S)
        if text.strip(): out.append((d["timestamp"], text.strip()))
    return out


def has(pattern: str, text: str) -> bool:
    return bool(re.search(rf"\b(?:{pattern})\b", text.replace("’", "'"), re.I))


def names(rec: dict, text: str) -> bool:
    kind, _, slug = rec["folder"].partition("-")
    n = rec.get("number") or (int(kind) if kind.isdigit() else None)
    return has("both|all", text) or bool(n and re.search(rf"#\s?0*{n}\b", text)) or slug.replace("-", " ") in text.lower().replace("-", " ")


def yes_in(rec: dict, said: list[tuple[str, str]], others: list[dict]) -> tuple[str, str]:
    """The message that says yes to this request. Anything unclear is a no."""
    if not said: raise Refused("the owner hasn't answered yet")
    found = None
    for i, (at, text) in enumerate(said):
        told = " ".join(s for s in re.split(r"(?<=[.!?])\s+|\n", text) if not s.rstrip().endswith("?"))
        if has(NO, re.sub(NAMED["rule"], " ", text, flags=re.I) if rec["kind"] == "rule" else text):
            found = None
            continue
        if has(NAMED[rec["kind"]], told) and has(YES + "|" + NAMED[rec["kind"]], told) or (i == 0 and has(YES, told)):
            open_then = [o for o in others if when(o["asked_at"]) < when(at)]
            if open_then and not names(rec, text): raise Refused(f"more than one question was open, and the answer doesn't say which: {text[:120]!r}")
            found = (at, text)
    if not found: raise Refused(f"no clear yes in the owner's last message: {said[-1][1][:160]!r}. Ask again, one question")
    return found


def grant(root: Path, rid: str, record: Path) -> dict:
    recs = load(root)
    rec = next((r for r in recs if r["id"] == rid), None)
    if not rec: raise Refused(f"nothing was asked under the name {rid}")
    if rec["status"] != "asked": raise Refused(f"{rid} is already {rec['status']}")
    others = [r for r in recs if r["id"] != rid and r["status"] == "asked" and now() - when(r["asked_at"]) < dt.timedelta(days=DAYS)]
    at, text = yes_in(rec, typed(record, when(rec["asked_at"])), others)
    rec |= {"status": "granted", "granted_at": stamp(now()), "said": text[:500], "said_at": at}
    save(root, rec)
    return rec


# ── commands ──────────────────────────────────────────────────────────────────
def ask(root: Path, a) -> dict:
    if a.kind == "voice":
        sys.path.insert(0, str(REPO / ".claude/skills/video-shorts/scripts"))
        from check_short import spoken
        script = a.what.resolve()
        raw = spoken(script)
        if not raw: raise Refused(f"no [VOICEOVER] text in {a.what}")
        if "[NEEDS" in raw: raise Refused("the script still has a [NEEDS: ...] marker")
        folder, content = home(script), {"text": plain(raw)}
        show = f"{len(raw.split())} words, {len(raw)} characters a take, at most {TAKES} takes"
    elif a.kind == "plan":
        sys.path.insert(0, str(REPO / "scripts/validation"))
        from checks import check_plan
        f = a.what.resolve(); m = re.fullmatch(r"month-plan-(\d{4}-\d\d)\.md", f.name)
        if not m: raise Refused("a month plan is named month-plan-YYYY-MM.md")
        if not a.hours: raise Refused("--hours: the hours a week the owner has")
        text = f.read_text(encoding="utf-8"); wrong = [w for level, w in check_plan(text, a.hours) if level == "FAIL"]
        if f"# Month plan: {m[1]}" not in text: wrong.append("the month in the file isn't the one in its name")
        if wrong: raise Refused("the plan isn't ready: " + "; ".join(wrong))
        folder, content = Path(f.stem), {"file": str(f.relative_to(root.resolve())), "hash": digest(f)}
        show = f"the plan for {m[1]}, {a.hours:g} hours a week"
    else:
        sys.path.insert(0, str(REPO / "scripts/pipeline"))
        packages = [a.what] if a.what.is_file() else match(a.what, "*.upload.md")
        if len(packages) != 1: raise Refused(f"expected one *.upload.md in {a.what}, found {len(packages)}")
        package = packages[0].resolve(); folder = home(package); md = package.read_text(encoding="utf-8")
        slug = package.name.removesuffix(".upload.md")
        v, t = re.search(r"\*\*Video:\*\*\s*`([^`]+\.mp4)`", md), re.search(r"^## Thumbnail\s*\n.*?`([^`]+\.(?:png|jpe?g))`", md, re.M | re.S)
        video, thumb = find(folder, v[1] if v else f"{slug}.mp4"), find(folder, t[1]) if t else None
        if not video.exists(): raise Refused(f"no video {video.name}")
        content = upload_content(package, video, thumb, "private" if a.publish_at else a.privacy, a.publish_at)
        show = f"{video.name}, {'public at ' + a.publish_at if a.publish_at else a.privacy + ' at once'}"
    rec = {"id": f"{folder.name}-{a.kind}", "kind": a.kind, "folder": folder.name, "status": "asked", "asked_at": stamp(now()), "show": show, "content": content}
    try: rec["number"] = json.loads((folder / "manifest.json").read_text(encoding="utf-8")).get("number")
    except (OSError, ValueError, AttributeError): pass  # a piece without a number is asked for by its name
    save(root, rec)
    return rec


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("ask"); q.add_argument("kind", choices=["voice", "upload", "plan"]); q.add_argument("what", type=Path)
    q.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private"); q.add_argument("--publish-at"); q.add_argument("--hours", type=float)
    g = sub.add_parser("grant"); g.add_argument("id")
    sub.add_parser("list")
    w = sub.add_parser("plan"); w.add_argument("month", nargs="?", default=dt.date.today().strftime("%Y-%m"))
    a = p.parse_args()
    try:
        if a.cmd == "plan":
            print(month_plan(REPO, a.month)); return 0
        if os.environ.get("FACTORY_RUN_ID"): raise Refused("an automatic run can't ask for or give approval")
        if a.cmd == "ask":
            rec = ask(REPO, a)
            print(f"Waiting for the owner: {rec['id']} ({rec['show']}).\nAsk it in the chat now, name {rec['folder']}, and end the turn. After the answer: python3 scripts/pipeline/approve.py grant {rec['id']}")
        elif a.cmd == "grant":
            rec = grant(REPO, a.id, record_file())
            print(f"Approved: {rec['id']} ({rec['show']}), by the owner's words: {rec['said']!r}")
        else:
            for r in load(REPO):
                state = "expired" if r["status"] == "granted" and r["kind"] != "plan" and not valid(r) else r["status"]
                print(f"{r['id']}: {state}, {r['show']}" + (f", takes {sum(r.get('takes', {}).values())}" if r["kind"] == "voice" else ""))
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"REFUSED: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
