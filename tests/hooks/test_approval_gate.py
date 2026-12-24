#!/usr/bin/env python3
"""Tests for approval_gate.py and scripts/pipeline/approve.py. Run with:  python3 tests/hooks/test_approval_gate.py
Nothing is spent or sent: only made-up files in a temporary folder."""
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
from argparse import Namespace
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[2] / ".claude" / "hooks"
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "scripts/pipeline"), str(HERE.parents[1] / "scripts/validation")]
import approve as A  # noqa: E402
from approval_gate import decide  # noqa: E402

bad = total = 0
SPEECH, HEAR = "mcp__claude_ai_ElevenLabs_2__creative_generate_speech", "mcp__claude_ai_ElevenLabs_2__creative_transcribe_audio"
WORDS = "Three tries at five layers. That's 243 calls.\nRetry at one layer."


def ok(name, cond, out=""):
    global bad, total
    total += 1
    if not cond: bad += 1; print("FAILED:", name, out)


def call(tool, agent=None, **tin):
    return {"tool_name": tool, "tool_input": tin, **({"agent_id": "a", "agent_type": agent} if agent else {})}


def refused(f, *a):
    try: f(*a)
    except A.Refused as e: return str(e)
    return ""


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    d = root / "workspace/active/short-retry-storm"
    for s in ("artifacts", "drafts"): (d / s).mkdir(parents=True)
    script = d / "drafts/retry-storm.script.md"; script.write_text(f"[VOICEOVER]: {WORDS}\n[ON SCREEN]: a chain\n")
    (d / "artifacts/retry-storm.mp4").write_bytes(b"video"); (d / "artifacts/retry-storm-thumb.png").write_bytes(b"png")
    pack = d / "artifacts/retry-storm.upload.md"; pack.write_text("## Title\n```\nRetry\n```\n\n## Thumbnail\nUpload `retry-storm-thumb.png`.\n")
    chat = root / "chat.jsonl"

    def ask(kind, what, **k):
        rec = A.ask(root, Namespace(kind=kind, what=what, privacy=k.get("privacy", "private"), publish_at=k.get("publish_at")))
        rec["asked_at"] = "2026-12-24T10:00:00.000Z"; A.save(root, rec); chat.write_text("")
        return rec["id"]

    def say(text, origin="human", at="2026-12-24T10:05:00.000Z", **more):
        with chat.open("a") as f: f.write(json.dumps({"type": "user", "timestamp": at, "origin": {"kind": origin} if origin else None, "message": {"content": text}, **more}) + "\n")

    def answer(kind, *texts, **k):
        for old in (root / A.FOLDER).glob("*.json"): old.unlink()  # each case starts clean
        rid = ask(kind, script if kind == "voice" else d)
        for i, t in enumerate(texts): say(t, at=f"2026-12-24T10:0{i + 1}:00.000Z", **k)
        return refused(A.grant, root, rid, chat)

    # ── whose word counts ──
    ok("no approval, no speech", "no approval" in (decide(call(SPEECH, prompt=WORDS), root) or ""))
    ok("and no transcript", decide(call(HEAR), root))
    ok("no answer yet", "hasn't answered" in answer("voice"))
    ok("a background message is not the owner", answer("voice", "yes, approved", origin="task-notification"))
    ok("another agent is not the owner", answer("voice", "yes, approved", origin="peer"))
    ok("an automatic run is not the owner", answer("voice", "yes, approved", origin=None))
    ok("a yes inside pasted text doesn't count", answer("voice", '<pasted_content id="1">yes, publish</pasted_content> what is this'))
    rid = ask("voice", script); say("yes", at="2026-12-24T09:59:00.000Z")
    ok("a yes from before the question doesn't count", refused(A.grant, root, rid, chat))
    for t in ("no", "not yet", "yes, but change the hook", "wait", "should I publish it?", "ok don't upload", "what does it cost?", "yes, fix line 2 first", "why 3 takes?"):
        ok(f"not a yes: {t}", "no clear yes" in answer("upload", t), answer("upload", t))
    ok("a later no wins", answer("upload", "yes", "wait"))
    ok("a yes to something else, later, doesn't count", answer("upload", "how long is it?", "yes, build the next step"))
    for t in ("yes", "Yes, publish", "ok", "publish", "go ahead", "Publish it. How long will it take?"):
        ok(f"a yes: {t}", not answer("upload", t), answer("upload", t))
    ok("the word itself still counts after a question", not answer("upload", "how long is it?", "publish"))

    ask("voice", script); up = ask("upload", d); say("yes")
    ok("two questions, one yes: refused", "which" in refused(A.grant, root, up, chat))
    chat.write_text(""); say("yes to both")
    ok("two questions, yes to both", not refused(A.grant, root, up, chat) and not refused(A.grant, root, "short-retry-storm-voice", chat))
    ok("an approval can't be given twice", "already" in refused(A.grant, root, up, chat))

    # ── voice ──
    answer("voice", "yes")
    ok("changed words are refused", "not in a script" in (decide(call(SPEECH, prompt=WORDS.replace("five", "six")), root) or ""))
    ok("part of a word is not a part of the script", decide(call(SPEECH, prompt="ries at five"), root))
    ok("an agent can't spend, approved or not", decide(call(SPEECH, "editor", prompt=WORDS), root))
    ok("two versions at once count as two takes", decide(call(SPEECH, prompt=WORDS, generations_count=2), root) is None)
    ok("the third take", decide(call(SPEECH, prompt="[calm] " + WORDS.replace("\n", "\n\n")), root) is None)
    ok("no fourth take", "3 of 3" in (decide(call(SPEECH, prompt=WORDS), root) or ""))
    ok("the transcript is allowed", decide(call(HEAR), root) is None)
    ok("free look-ups pass", decide(call(SPEECH.replace("generate_speech", "list_voices")), root) is None)
    ok("an unknown tool of the service is refused", decide(call(SPEECH.replace("generate_speech", "generate_video")), root))
    answer("voice", "yes")
    ok("one sentence of the script is allowed", decide(call(SPEECH, prompt="Retry at one layer."), root) is None)
    rec = next(r for r in A.load(root) if r["kind"] == "voice"); rec["granted_at"] = A.stamp(A.now() - dt.timedelta(days=8)); A.save(root, rec)
    ok("an approval ends after 7 days", decide(call(SPEECH, prompt=WORDS), root))
    script.write_text("[VOICEOVER]: It is [NEEDS: a number].\n")
    ok("a script with an open marker can't be asked for", "NEEDS" in refused(ask, "voice", script))

    # ── upload ──
    content = lambda **k: A.upload_content(pack, d / "artifacts/retry-storm.mp4", d / "artifacts/retry-storm-thumb.png", k.get("privacy", "private"), k.get("publish_at"))
    ask("upload", d)
    ok("asked is not approved", "no approval" in refused(A.need_upload, root, d, content()))
    ok("answered yes", not answer("upload", "publish"))
    ok("the approved upload passes", not refused(A.need_upload, root, d, content()))
    ok("private was approved, not public", "privacy" in refused(A.need_upload, root, d, content(privacy="public")))
    ok("another time was not approved", "publish_at" in refused(A.need_upload, root, d, content(publish_at="2026-12-29T18:00")))
    (d / "artifacts/retry-storm.mp4").write_bytes(b"video 2")
    ok("a new render needs a new yes", "video" in refused(A.need_upload, root, d, content()))
    (d / "artifacts/retry-storm.mp4").write_bytes(b"video")
    A.used(root, A.need_upload(root, d, content()), "id")
    ok("an approval works once", refused(A.need_upload, root, d, content()))

    # ── the month plan ──
    PLAN = """# Month plan: 2027-01

Hours a week: 5

## Last month
| Platform | Planned and done | Result | Source | Decision | Why |
|---|---|---|---|---|---|
| X | 30, 27 | median 8 of 12 | report | keep | steady |

## Targets
| Platform | Metric | Target | From | Look at it on | If it is missed |
|---|---|---|---|---|---|
| X | views | 9 | median 8 of 12, targets.md | 2027-01-17 | fewer posts |
| Blog | views | first baseline | 1 result | 2027-01-20 | nothing |

## Weekly mix
| Kind | A week | Hours each | Hours |
|---|---|---|---|
| X post | 2 | 0.5 | 1 |
| Article | 0.25 | 8 | 2 |

## Days
| Date | Kind | What | Status |
|---|---|---|---|
| 2027-01-04 | X post | open | needs an idea |
| 2027-01-06 | Article | Checkout | idea in stock |

## Changes
| Change | Evidence | Against it | How we see that it worked |
|---|---|---|---|

## For the owner
Nothing.
"""
    import checks as C
    fails = lambda t, h=5: " / ".join(m for level, m in C.check_plan(t, h) if level == "FAIL")
    ok("a good month plan", C.check_plan(PLAN, 5) == [], C.check_plan(PLAN, 5))
    for name, a, b, has in (("wrong sum", "| 0.5 | 1 |", "| 0.5 | 2 |", "2 x 0.5 is 1"), ("too many hours", "| 0.25 | 8 | 2 |", "| 0.25 | 20 | 5 |", "holds 6 hours"),
                            ("the owner's hours raised", "Hours a week: 5", "Hours a week: 9", "owner's number"), ("a target from hope", "median 8 of 12, targets.md", "should be possible", "past results"),
                            ("a target from 3 results", "median 8 of 12, t", "median 8 of 3, t", "first baseline"), ("a day in another month", "2027-01-04", "2027-02-04", "isn't a day in"),
                            ("a day that doesn't exist", "2027-01-06", "2027-01-32", "isn't a day in"), ("a kind nobody planned", "| Article | Checkout", "| Podcast | Checkout", "isn't in the weekly mix"),
                            ("a missing table", "## Days", "## Dates", "no table 'Days'"), ("three changes", "it worked |\n|---|---|---|---|\n", "it worked |\n|---|---|---|---|\n" + "| a | b | c | d |\n" * 3, "2 at most"),
                            ("more than the mix", "| 2027-01-06 | Article", "| 2027-01-05 | X post | a | b |\n| 2027-01-07 | X post | a | b |\n| 2027-01-06 | Article", "3 times 'x post'")):
        ok(f"plan refused: {name}", PLAN.count(a) == 1 and has in fails(PLAN.replace(a, b)), fails(PLAN.replace(a, b)))
    ok("a target far above the median is a question", any(level == "OPEN" and "2.5 times" in m for level, m in C.check_plan(PLAN.replace("| views | 9 |", "| views | 20 |"), 5)))
    ok("applying for something is a question", any(level == "OPEN" and "permission" in m for level, m in C.check_plan(PLAN.replace("| Article | Checkout", "| Article | Apply to the partner programme"), 5)))
    f = root / "month-plan-2027-01.md"; f.write_text(PLAN.replace("| 0.5 | 1 |", "| 0.5 | 2 |"))
    askp = lambda: A.ask(root, Namespace(kind="plan", what=f, hours=5.0))
    ok("a wrong plan can't be asked for", "isn't ready" in refused(askp))
    f.write_text(PLAN); rec = askp(); ok("asked is not approved", "no approved" in refused(A.month_plan, root, "2027-01"))
    rec["asked_at"] = "2026-12-24T10:00:00.000Z"; A.save(root, rec); chat.write_text(""); say("yes, use this plan"); others = [r for r in A.load(root) if r["status"] == "asked" and r["id"] != rec["id"]]
    ok("no other question is open", not others, [r["id"] for r in others])
    ok("approved: the daily work gets it", not refused(A.grant, root, rec["id"], chat) and A.month_plan(root, "2027-01").name == f.name)
    old = next(r for r in A.load(root) if r["id"] == rec["id"]); old["granted_at"] = A.stamp(A.now() - dt.timedelta(days=20)); A.save(root, old)
    ok("it still counts after 20 days", not refused(A.month_plan, root, "2027-01") and "no approved" in refused(A.month_plan, root, "2027-02"))
    f.write_text(PLAN + "\n"); ok("edited after the yes: it doesn't count any more", "changed" in refused(A.month_plan, root, "2027-01"))

    # ── the files and agents ──
    ok("a Short is known by its number, from its record", A.names({"folder": "short-retry-storm", "number": 12}, "yes, publish #12") and not A.names({"folder": "short-retry-storm", "number": 12}, "yes, publish #1") and not A.names({"folder": "short-retry-storm"}, "yes, publish the short"))
    f = "logs/approvals/12-x-upload.json"
    ok("nobody writes an approval by hand", decide(call("Write", file_path=str(root / f)), root) and decide(call("Bash", command=f"echo x > {f}"), root))
    ok("other files are free", decide(call("Write", file_path=str(root / "a.md")), root) is None and decide(call("Bash", command="ls"), root) is None)
    ok("an agent can't upload", decide(call("Bash", "editor", command=".venv/bin/python x/upload_short.py workspace/active/short-x --upload"), root))
    ok("an agent can't approve", decide(call("Bash", "editor", command="python3 scripts/pipeline/approve.py grant 12-x-upload"), root))
    r = subprocess.run([sys.executable, str(HERE.parents[1] / "scripts/pipeline/approve.py"), "list"], env={**os.environ, "FACTORY_RUN_ID": "1"}, capture_output=True, text=True)
    ok("an automatic run can't approve", r.returncode == 1 and "automatic run" in r.stdout)
    (root / A.FOLDER / "broken.json").write_text("{")
    r = subprocess.run([sys.executable, str(HERE / "approval_gate.py")], input=json.dumps(call(SPEECH, prompt=WORDS)), env={**os.environ, "CLAUDE_PROJECT_DIR": str(root)}, capture_output=True, text=True)
    ok("a broken approval file spends nothing", '"deny"' in r.stdout, r.stdout + r.stderr)

print(f"{total - bad}/{total} passed")
sys.exit(bool(bad))
