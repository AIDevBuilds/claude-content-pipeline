#!/usr/bin/env python3
"""Team logs (G17): the run log and each piece's decision log.

    # add a run line by hand (results, tokens, notes the hook can't see)
    python3 scripts/team_log.py run --agent reviewer --piece 2026-12-20-retry-budget \\
        --result PASS --tokens 41000 --minutes 3 --note "round 2"

    # one row per decision in the piece's own folder (decisions.tsv)
    python3 scripts/team_log.py decision blog-data/archive/2026-12-20-retry-budget \\
        --step "hook choice" --choice "option B" --why "matches the article's claim" --who owner

    # the last runs
    python3 scripts/team_log.py tail [-n 20]

Runs go to private/team/runs.jsonl (the SubagentStop hook adds a line for every agent run).
Decision rows are tab-separated: date, step, choice, why, who. They are the record of who
decided what, for the 7-day reads and as human-process proof. Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RUNS = REPO / "private" / "team" / "runs.jsonl"
RESULTS = ("PASS", "REVISE", "FAIL", "DONE", "STOPPED", "ERROR")
DECISION_HEADER = "date\tstep\tchoice\twhy\twho\n"


def clean(s: str) -> str:
    return " ".join(str(s).split())  # no tabs or newlines inside a TSV cell


def add_run(a: argparse.Namespace, runs: Path = RUNS) -> dict:
    line = {"ts": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "event": "manual",
            "agent_type": a.agent, "piece": a.piece, "result": a.result, "tokens": a.tokens,
            "minutes": a.minutes, "note": a.note}
    line = {k: v for k, v in line.items() if v is not None}
    runs.parent.mkdir(parents=True, exist_ok=True)
    with runs.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")
    return line


def add_decision(a: argparse.Namespace) -> Path:
    folder = Path(a.folder)
    if not folder.is_dir():
        sys.exit(f"no such piece folder: {folder}")
    f = folder / "decisions.tsv"
    new = not f.exists()
    with f.open("a", encoding="utf-8") as out:
        if new:
            out.write(DECISION_HEADER)
        out.write("\t".join([dt.date.today().isoformat(), clean(a.step), clean(a.choice),
                             clean(a.why), clean(a.who)]) + "\n")
    return f


def tail(n: int, runs: Path = RUNS) -> list[str]:
    if not runs.is_file():
        return []
    return runs.read_text(encoding="utf-8").splitlines()[-n:]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="append a run line")
    r.add_argument("--agent", required=True)
    r.add_argument("--piece")
    r.add_argument("--result", choices=RESULTS, required=True)
    r.add_argument("--tokens", type=int)
    r.add_argument("--minutes", type=float)
    r.add_argument("--note")
    d = sub.add_parser("decision", help="append a decision row to <folder>/decisions.tsv")
    d.add_argument("folder")
    d.add_argument("--step", required=True)
    d.add_argument("--choice", required=True)
    d.add_argument("--why", required=True)
    d.add_argument("--who", required=True, help="owner, or the agent's id")
    t = sub.add_parser("tail", help="show the last run lines")
    t.add_argument("-n", type=int, default=20)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        print(json.dumps(add_run(a)))
    elif a.cmd == "decision":
        print(f"logged in {add_decision(a)}")
    else:
        print("\n".join(tail(a.n)) or "no runs logged yet")
    return 0


if __name__ == "__main__":
    sys.exit(main())
