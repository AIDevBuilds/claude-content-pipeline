#!/usr/bin/env python3
"""
PreToolUse guard (G26): git safety.

Subagents never change git or GitHub state: only reading commands (status, diff, log, show,
blame, ls-files, rev-parse, grep, describe, shortlog, config --get, branch listing) pass.
Commit, push, merge, rebase, reset, checkout/switch, tag, stash, clean, restore and the
like are refused, and so are writing `gh` commands (pr create/merge/edit/close, repo,
release, issue, writing `gh api` calls). Only the owner commits.

Everyone, the main session included:
  - no skipping hooks or signing: --no-verify, `commit -n`, --no-gpg-sign,
    `-c commit.gpgsign=false`, `-c core.hooksPath=...`;
  - no force-push to main or master, and no deleting them.

Contract: payload JSON on stdin; a deny decision on stdout, or nothing. Exit 0.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hooklib import agent_type, deny, read_payload, segments, strip_prefix, words  # noqa: E402

PROTECTED = {"main", "master"}
GIT_READ = {"status", "diff", "log", "show", "blame", "ls-files", "ls-tree", "rev-parse", "grep",
            "describe", "shortlog", "cat-file", "rev-list", "merge-base", "show-ref", "help", "version"}
GH_READ = {("pr", "view"), ("pr", "list"), ("pr", "diff"), ("pr", "checks"), ("pr", "status"),
           ("repo", "view"), ("issue", "view"), ("issue", "list"), ("run", "view"), ("run", "list"),
           ("release", "view"), ("release", "list"), ("search", None), ("auth", "status")}
GIT_GLOBAL_WITH_ARG = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}


def split_git(w: list[str]) -> tuple[list[str], str | None, list[str]]:
    """git [global opts] <sub> [args] -> (config pairs from -c, sub, args)."""
    i, conf = 1, []
    while i < len(w):
        a = w[i]
        if a in GIT_GLOBAL_WITH_ARG:
            if a == "-c" and i + 1 < len(w):
                conf.append(w[i + 1])
            i += 2
        elif a.startswith("-"):
            if a.startswith("-c") and len(a) > 2:
                conf.append(a[2:])
            i += 1
        else:
            return conf, a, w[i + 1:]
    return conf, None, []


def bypass(conf: list[str], sub: str | None, args: list[str]) -> str | None:
    if "--no-verify" in args or (sub == "commit" and any(re.fullmatch(r"-[a-zA-Z]*n[a-zA-Z]*", a) for a in args)):
        return "skips the commit hooks (--no-verify)"
    if "--no-gpg-sign" in args:
        return "skips commit signing (--no-gpg-sign)"
    for c in conf:
        k = c.split("=", 1)[0].lower()
        if k == "commit.gpgsign" and c.split("=", 1)[-1].lower() in ("false", "0", "no", "off"):
            return "turns commit signing off (-c commit.gpgsign=false)"
        if k == "core.hookspath":
            return "redirects the hooks (-c core.hooksPath)"
    return None


def touches_protected(sub: str | None, args: list[str]) -> str | None:
    if sub == "push":
        force = any(a in ("-f", "--force") or a.startswith("--force-with-lease") or a.startswith("--force-if-includes")
                    for a in args)
        refs = [a for a in args if not a.startswith("-")][1:]  # after the remote
        for r in refs:
            plus, dst = r.startswith("+"), r.lstrip("+").split(":")[-1]
            if dst in PROTECTED and (force or plus):
                return f"force-pushes {dst}"
            deleting = r.startswith(":") or "--delete" in args or "-d" in args
            if deleting and dst in PROTECTED:
                return f"deletes {dst} on the remote"
    if sub == "branch" and any(a in ("-D", "-d", "--delete") for a in args) and PROTECTED & set(args):
        return "deletes main or master"
    return None


def subagent_write(w: list[str]) -> str | None:
    if w[0] == "git":
        _, sub, args = split_git(w)
        if sub is None or sub in GIT_READ:
            return None
        if sub == "branch" and all(a in ("-a", "-r", "-v", "-vv", "--list", "--show-current") for a in args):
            return None
        if sub == "config" and any(a in ("--get", "--get-all", "--list", "-l") for a in args):
            return None
        if sub == "remote" and (not args or args[0] in ("-v", "show", "get-url")):
            return None
        if sub == "stash" and args[:1] == ["list"]:
            return None
        if sub == "tag" and (not args or args[0] in ("-l", "--list")):
            return None
        return f"git {sub}"
    if w[0] == "gh" and len(w) >= 2:
        area, verb = w[1], (w[2] if len(w) > 2 else None)
        if (area, verb) in GH_READ or (area, None) in GH_READ:
            return None
        if area == "api":
            method = next((w[i + 1].upper() for i, a in enumerate(w) if a in ("-X", "--method") and i + 1 < len(w)), None)
            writes = method in ("POST", "PUT", "PATCH", "DELETE") or any(a in ("-f", "-F", "--field", "--raw-field", "--input") for a in w)
            return f"gh api {method or 'with fields'}" if writes else None
        return f"gh {area} {verb or ''}".strip()
    return None


def decide(payload: dict) -> str | None:
    if payload.get("tool_name") != "Bash":
        return None
    who = agent_type(payload)
    for seg in segments((payload.get("tool_input") or {}).get("command", "")):
        w = words(strip_prefix(seg))
        if not w:
            continue
        if w[0] == "git":
            conf, sub, args = split_git(w)
            why = bypass(conf, sub, args) or touches_protected(sub, args)
            if why:
                return f"Refused: this {why}. Hooks, signing and main stay intact for everyone (G26)."
        if who is not None:
            what = subagent_write(w)
            if what:
                return (f"Refused: '{what}' changes git or GitHub, and agents never do (G26; only the owner "
                        "commits). Say in your hand-over what should be committed and why.")
    return None


def main() -> int:
    payload = read_payload()
    if payload is None:
        return 0
    why = decide(payload)
    if why:
        deny(why)
    return 0


if __name__ == "__main__":
    sys.exit(main())
