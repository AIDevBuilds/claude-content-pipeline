#!/usr/bin/env python3
"""Tests for log_run.py and scripts/team_log.py. Run with:  python3 .claude/hooks/test_log_run.py"""

import argparse
import io
import json
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / "scripts"))
import log_run  # noqa: E402
import team_log  # noqa: E402

PAYLOAD = {"hook_event_name": "SubagentStop", "session_id": "s1", "agent_id": "a9",
           "agent_type": "content-pipeline:reviewer", "transcript_path": "/never/read",
           "background_tasks": [{"id": "a9", "description": "Review the X post", "status": "running"},
                                {"id": "zz", "description": "other"}]}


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
    bad = [n for n, ok in checks if not ok]
    for n in bad:
        print("FAILED:", n)
    print(f"{len(checks) - len(bad)}/{len(checks)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
