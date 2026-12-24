#!/usr/bin/env python3
"""Tests for log_run.py and scripts/reporting/team_log.py. Run with:  python3 tests/hooks/test_log_run.py"""

import argparse
import datetime as dt
import io
import json
import os
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parents[2] / ".claude" / "hooks"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / "scripts/reporting"))
import log_run  # noqa: E402
import team_log  # noqa: E402

PAYLOAD = {"hook_event_name": "SubagentStop", "session_id": "s1", "agent_id": "a9",
           "agent_type": "content-pipeline:reviewer", "transcript_path": "/never/read",
           "background_tasks": [{"id": "a9", "description": "Review the X post", "status": "running"},
                                {"id": "zz", "description": "other"}]}


def health_checks() -> list[tuple[str, bool]]:
    """One team: writer ran, reviewer failed twice and has one huge run, seo is silent, one run never finished."""
    now, out = dt.datetime.now(dt.timezone.utc), []
    ago = lambda **k: (now - dt.timedelta(**k)).isoformat()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        log, team, rec = tmp / "runs.jsonl", tmp / "agents", tmp / "projects"
        team.mkdir()
        for name in ("writer", "reviewer", "seo"):
            (team / f"{name}.md").write_text("x")

        def run(i, agent, new, finished=True, days=1, usage=True):
            d = rec / "s1" / "subagents"
            d.mkdir(parents=True, exist_ok=True)
            (d / f"agent-{i}.meta.json").write_text(json.dumps({"agentType": agent, "description": f"task {i}", "finished": finished}))
            msg = {"type": "assistant", "timestamp": ago(days=days), "message": {"id": "m1", "content": "private words"}}
            if usage:
                msg["message"]["usage"] = {"input_tokens": 1, "cache_creation_input_tokens": new - 2, "output_tokens": 1, "cache_read_input_tokens": 7}
            (d / f"agent-{i}.jsonl").write_text((json.dumps(msg) + "\n") * 3 + '{"half a li')

        check = lambda: team_log.health(7, log, team, rec, now)
        out.append(("health: nothing to read is not fine", check()[0] == 2))
        line = lambda **k: json.dumps({"ts": ago(days=1), "event": "subagent_stop", **k}) + "\n"
        for i in range(6):
            run(f"r{i}", "reviewer", 100)
        run("big", "plugin:reviewer", 1000)
        run("w1", "writer", 500, usage=False)
        run("w2", "writer", 500, finished=False)
        log.write_text(json.dumps({"ts": ago(days=20), "event": "agent_start", "agent_type": "seo"}) + "\n" + line(agent_type="unknown", agent_id="zz")
                       + "".join(line(agent_type="reviewer", agent_id=i) for i in ["big", *(f"r{i}" for i in range(6))]) + "broken\n")
        code, lines = check()
        text = "\n".join(lines)
        out.append(("health: silent agent named with its last run", code == 1 and "silent: seo, last run" in text and "silent: writer" not in text))
        out.append(("health: a run that never finished", "never finished: writer, task w2" in text))
        out.append(("health: a run the log missed", "not in the run log: 2 finished run(s) of writer" in text))
        out.append(("health: 10 times the usual, and one message counted once", "used 10.0 times the usual: reviewer, task big" in text))
        out.append(("health: no recorded result is missing, not zero fails", "fails: missing" in text and "usage of 1 run(s): missing" in text))
        out.append(("health: broken line reported, no text from a run shown", "1 line(s) of the run log" in text and "private" not in text and "unknown" not in text))
        with log.open("a") as f:
            f.write(line(agent_type="reviewer", result="FAIL") + line(agent_type="reviewer", result="ERROR", note="no verdict") + line(agent_type="writer", result="FAIL"))
        text = "\n".join(check()[1])
        out.append(("health: two fails are repeated, one is not", "repeated fails: reviewer, 2 of 2 runs, last: no verdict" in text and "repeated fails: writer" not in text))
        text = "\n".join(team_log.health(7, log, team, tmp / "none", now)[1])
        out.append(("health: without the records, usage is missing", "usage and unfinished runs: missing" in text))
    return out


def main() -> int:
    checks = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        log = tmp / "team" / "runs.jsonl"
        log_run.write(PAYLOAD, log)
        log_run.write(dict(PAYLOAD, agent_id="zz", agent_type="writer"), log)
        lines = [json.loads(l) for l in log.read_text().splitlines()]
        checks.append(("hook writes one line per run", len(lines) == 2))
        checks.append(("line carries type, id and task", lines[0]["agent_type"] == "content-pipeline:reviewer"
                       and lines[0]["agent_id"] == "a9" and lines[0]["task"] == "Review the X post"))
        checks.append(("task matched by id", lines[1]["task"] == "other"))
        checks.append(("transcript path never logged", "never" not in log.read_text()))
        log_run.write({"hook_event_name": "PreToolUse", "tool_name": "Agent", "session_id": "s1",
                       "tool_input": {"description": "Draft the post", "subagent_type": "writer", "prompt": "secret prompt"}}, log)
        start = json.loads(log.read_text().splitlines()[-1])
        checks.append(("start line has task and type, not the prompt", start["event"] == "agent_start"
                       and start["task"] == "Draft the post" and start["agent_type"] == "writer"
                       and "secret" not in log.read_text()))
        log_run.write(dict(PAYLOAD, last_assistant_message="VERDICT: PASS " + "x" * 400), log)
        stop = json.loads(log.read_text().splitlines()[-1])
        checks.append(("summary capped at 200 chars", stop["summary"].startswith("VERDICT: PASS") and len(stop["summary"]) == 200))
        # The hook never blocks and never crashes on junk.
        sys.stdin = io.StringIO("not json")
        out = io.StringIO()
        with redirect_stdout(out):
            rc = log_run.main()
        checks.append(("junk input: exit 0, no output", rc == 0 and out.getvalue() == ""))
        os.environ["CLAUDE_PROJECT_DIR"] = str(tmp)
        for kind in (None, "writer"):
            sys.stdin = io.StringIO(json.dumps(dict(PAYLOAD, agent_type=kind, cwd=str(tmp))))
            log_run.main()
        hooked = (tmp / log_run.LOG_REL).read_text().splitlines()
        checks.append(("a helper without an agent type is not logged", len(hooked) == 1 and '"writer"' in hooked[0]))

        a = argparse.Namespace(agent="reviewer", piece="p1", result="PASS", tokens=1200, minutes=2.5, note=None)
        team_log.add_run(a, log)
        last = json.loads(log.read_text().splitlines()[-1])
        checks.append(("manual run line", last["result"] == "PASS" and last["tokens"] == 1200 and "note" not in last))
        checks.append(("tail returns the last lines", len(team_log.tail(2, log)) == 2))

        piece = tmp / "2026-12-20-x"
        piece.mkdir()
        for i in range(2):
            team_log.add_decision(argparse.Namespace(folder=str(piece), step=f"step {i}", choice="B\tC",
                                                     why="line\nbreak", who="owner"))
        rows = (piece / "decisions.tsv").read_text().splitlines()
        checks.append(("decision log: header once, one row each", rows[0] == "date\tstep\tchoice\twhy\twho" and len(rows) == 3))
        checks.append(("tabs and newlines kept out of cells", all(len(r.split("\t")) == 5 for r in rows)))
    checks += health_checks()
    bad = [n for n, ok in checks if not ok]
    for n in bad:
        print("FAILED:", n)
    print(f"{len(checks) - len(bad)}/{len(checks)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
