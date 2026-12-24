#!/usr/bin/env python3
"""Team logs (G17): the run log and each piece's decision log.

    # add a run line by hand (results, tokens, notes the hook can't see)
    python3 scripts/reporting/team_log.py run --agent reviewer --piece 2026-12-20-retry-budget \\
        --result PASS --tokens 41000 --minutes 3 --note "round 2"

    # one row per decision in the piece's own folder (decisions.tsv)
    python3 scripts/reporting/team_log.py decision workspace/published/articles/2026-12-20-retry-budget \\
        --step "hook choice" --choice "option B" --why "matches the article's claim" --who owner

    # the weekly health check of all agents (G18): silent agents, repeated fails, runs that never finished, usage
    python3 scripts/reporting/team_log.py health [--days 7]        exit 0 fine, 1 something to look at, 2 could not check

    # the last runs
    python3 scripts/reporting/team_log.py tail [-n 20]

Runs go to logs/runs.jsonl (the SubagentStop hook adds a line for every agent run).
Decision rows are tab-separated: date, step, choice, why, who. They are the record of who
decided what, for the 7-day reads and as human-process proof. Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUNS = REPO / "logs" / "runs.jsonl"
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


def agent_records(folder: Path, since: dt.datetime) -> list[dict]:
    """Every agent run from the records that Claude Code keeps on this machine. Only counts, times and names are read, no text."""
    out = []
    for meta in folder.glob("*/subagents/**/agent-*.meta.json"):
        body = meta.with_name(meta.name.replace(".meta.json", ".jsonl"))
        try:
            if dt.datetime.fromtimestamp(body.stat().st_mtime, dt.timezone.utc) < since: continue
            m, use, times = json.loads(meta.read_text(encoding="utf-8")), {}, []
            for line in body.open(encoding="utf-8", errors="replace"):
                try: d = json.loads(line)
                except json.JSONDecodeError: continue  # the last line of a run that is still being written
                if d.get("timestamp"): times.append(d["timestamp"])
                msg = d.get("message") or {}
                if d.get("type") == "assistant" and msg.get("usage"): use[msg.get("id")] = msg["usage"]  # one message fills several lines
        except (OSError, ValueError): continue
        if not times: continue
        n = lambda *keys: sum(u.get(k) or 0 for u in use.values() for k in keys)
        out.append({"id": body.stem.removeprefix("agent-"), "agent": str(m.get("agentType")).split(":")[-1], "task": m.get("description"),
                    "start": dt.datetime.fromisoformat(min(times).replace("Z", "+00:00")), "end": dt.datetime.fromisoformat(max(times).replace("Z", "+00:00")),
                    "finished": m.get("finished"), "new": n("input_tokens", "cache_creation_input_tokens", "output_tokens") if use else None,
                    "reread": n("cache_read_input_tokens") if use else None})
    return out


def health(days: int = 7, runs: Path = RUNS, agents: Path = REPO / ".claude" / "agents", records: Path | None = None,
           now: dt.datetime | None = None) -> tuple[int, list[str]]:
    """What a person should look at. A number nobody recorded is called missing, never zero."""
    now = now or dt.datetime.now(dt.timezone.utc)
    since, month = now - dt.timedelta(days=days), now - dt.timedelta(days=28)
    records = records or Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(REPO))
    look, info, gaps, log, broken = [], [], [], [], 0
    for line in runs.read_text(encoding="utf-8").splitlines() if runs.is_file() else []:
        try:
            r = json.loads(line)
            r["at"], r["agent"] = dt.datetime.fromisoformat(r["ts"]), str(r["agent_type"]).split(":")[-1]
            if r["agent"] != "unknown": log.append(r)
        except (ValueError, KeyError, TypeError): broken += 1
    seen = agent_records(records, month) if records.is_dir() else []
    if not log and not seen: return 2, [f"could not check: no run log at {runs} and no agent records"]
    if broken: look.append(f"{broken} line(s) of the run log can't be read")
    if not log: gaps.append("the run log is empty")
    if not records.is_dir(): gaps.append("usage and unfinished runs: missing, Claude Code's records were not found")

    team = sorted(p.stem for p in agents.glob("*.md"))
    for name in team:
        last = max([r["at"] for r in log if r["agent"] == name] + [r["end"] for r in seen if r["agent"] == name], default=None)
        if not last or last < since: look.append(f"silent: {name}, {f'last run {last:%d %b}' if last else 'no run in the log or in the last 28 days'}")

    results = [r for r in log if r.get("result") and r["at"] >= since]
    if not results: gaps.append(f"fails: missing, no run of the last {days} days has a recorded result")
    for name in sorted({r["agent"] for r in results}):
        bad = [r for r in results if r["agent"] == name and r["result"] in ("FAIL", "ERROR", "STOPPED")]
        if len(bad) > 1: look.append(f"repeated fails: {name}, {len(bad)} of {sum(r['agent'] == name for r in results)} runs" + (f", last: {bad[-1]['note']}" if bad[-1].get("note") else ""))

    week = [r for r in seen if r["end"] >= since]
    for r in week:
        if r["finished"] is False or r["finished"] is None and r["new"] is None:
            if now - r["end"] > dt.timedelta(hours=2): look.append(f"never finished: {r['agent']}, {r['task']} ({r['start']:%d %b})")
    known, first = {r.get("agent_id") for r in log}, min((r["at"] for r in log), default=None)
    unlogged = [r["agent"] for r in week if first and r["start"] > first and r["id"] not in known and now - r["end"] > dt.timedelta(minutes=5)]
    for name in sorted(set(unlogged)): look.append(f"not in the run log: {unlogged.count(name)} finished run(s) of {name}")

    counted = [r for r in week if r["new"] is not None]
    size = lambda r: f"{r['new']:,} new tokens, {r['reread']:,} cached rereads"
    if counted:
        info.append(f"{len(week)} agent runs in {days} days: {sum(r['new'] for r in counted):,} new tokens, {sum(r['reread'] for r in counted):,} cached rereads")
        info += ["largest three:"] + [f"  {r['agent']}, {r['task']} ({r['start']:%d %b}): {size(r)}" for r in sorted(counted, key=lambda r: -r["new"])[:3]]
        if len(counted) < len(week): gaps.append(f"usage of {len(week) - len(counted)} run(s): missing")
    elif records.is_dir(): info.append(f"no agent runs in {days} days")
    for r in counted:
        if r["agent"] not in team: continue  # a general helper does another job each time, so it has no "usual"
        others = [o["new"] for o in seen if o["agent"] == r["agent"] and o is not r and o["new"] is not None]
        if len(others) >= 5 and r["new"] > 3 * statistics.median(others):
            look.append(f"used {r['new'] / statistics.median(others):.1f} times the usual: {r['agent']}, {r['task']} ({r['start']:%d %b})")
    return (1 if look else 0), [*(f"LOOK  {x}" for x in look), *(f"?     {x}" for x in gaps), *info]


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
    h = sub.add_parser("health", help="silent agents, repeated fails, unfinished runs, usage")
    h.add_argument("--days", type=int, default=7)
    t = sub.add_parser("tail", help="show the last run lines")
    t.add_argument("-n", type=int, default=20)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        print(json.dumps(add_run(a)))
    elif a.cmd == "decision":
        print(f"logged in {add_decision(a)}")
    elif a.cmd == "health":
        code, lines = health(a.days)
        print("\n".join(lines))
        return code
    else:
        print("\n".join(tail(a.n)) or "no runs logged yet")
    return 0


if __name__ == "__main__":
    sys.exit(main())
