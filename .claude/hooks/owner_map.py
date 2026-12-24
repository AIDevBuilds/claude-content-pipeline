#!/usr/bin/env python3
"""
PreToolUse guard (G10): agents write only what their job needs.

Refused by default: an agent (subagent, or one started by itself) may write a project file
only when OWNERS below names it for that path. Everything else is refused, including rules,
agents, skills, hooks, scripts, config, the profile and any file nobody listed. An agent
that writes files gets a line here first.

Scope: agents only. The main session is the owner's own session and is not limited here.

Checked tools: Edit, Write, MultiEdit, NotebookEdit (also outside the project, except the
temp folders), and Bash segments that write a path (redirects, tee, cp, mv, sed -i, touch,
truncate). A script an agent runs through Bash is not seen: give such an agent no Bash.
"""

from __future__ import annotations

import fnmatch
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hooklib import agent_type, deny, project_dir, read_payload, rel_path, segments, strip_prefix, words  # noqa: E402

FILE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
REDIRECT = re.compile(r">>?\s*(['\"]?)([^\s'\"]+)\1")


# {agent: the paths it may write}. Project-relative fnmatch globs; `*` also crosses folders.
OWNERS: dict[str, tuple[str, ...]] = {
    "scout": (
        "workspace/backlog/post-ideas.md",
        "workspace/backlog/topic-ideas.md",
        "workspace/backlog/shorts-plan.md",
    ),
    "researcher": (
        "workspace/active/*/research/research-brief.md",
        "workspace/active/*/research/concept-deepdive.md",
        "knowledge/research/*",
    ),
    "writer": (
        "workspace/active/*/plan.md",
        "workspace/active/*/drafts/draft.md",
        "workspace/active/*/drafts/post.md",
        "workspace/active/*/drafts/script.md",
        "workspace/active/*/drafts/coding-prompts.md",
        "workspace/active/*/drafts/issue-*",
        "workspace/active/*/drafts/*.script.md",
        "workspace/active/*/artifacts/article.md",
        "workspace/active/*/artifacts/medium.html",
        "workspace/active/*/artifacts/seo-and-publish.md",
        "workspace/active/*/artifacts/sharing-posts.md",
        "workspace/active/*/artifacts/youtube-seo.md",
        "workspace/active/*/artifacts/*.upload.md",
    ),
    "designer": (
        "workspace/active/*/working-files/*.card.json",
        "workspace/active/*/working-files/*.flow.json",
        "workspace/active/*/working-files/*.svg",
        "workspace/active/*/working-files/*.thumb.json",
    ),
    "editor": (
        "workspace/active/*/working-files/*.shots.md",
        "workspace/active/*/working-files/*.voice.json",
        "workspace/active/short-*/working-files/*.json",
    ),
    "strategist": (
        "workspace/planning/month-plan-*.md",
    ),
}
TEMP = ("/tmp/", "/private/tmp/", tempfile.gettempdir().rstrip("/") + "/")


def written_paths(tool: str, tin: dict) -> list[str]:
    if tool in FILE_TOOLS:
        return [tin.get("file_path") or tin.get("notebook_path") or ""]
    if tool != "Bash":
        return []
    out: list[str] = []
    for seg in segments(tin.get("command", "")):
        out += [m.group(2) for m in REDIRECT.finditer(seg) if m.group(2) not in ("/dev/null", "&1", "&2")]
        w = words(strip_prefix(seg))
        if not w:
            continue
        if w[0] in ("tee", "touch", "truncate"):
            out += [a for a in w[1:] if not a.startswith("-")]
        elif w[0] in ("cp", "mv", "install", "rsync") and len(w) >= 3:
            out.append(w[-1])
        elif w[0] == "sed" and any(a == "-i" or a.startswith("-i") or a == "--in-place" for a in w[1:]):
            out.append(w[-1])
    return out


def decide(payload: dict) -> str | None:
    who = agent_type(payload)
    if who is None:
        return None
    base = project_dir(payload)
    tool = payload.get("tool_name", "")
    for path in written_paths(tool, payload.get("tool_input") or {}):
        if not path:
            continue
        rel = rel_path(path, base)
        if rel is None:
            full = os.path.normpath(os.path.expanduser(path))
            if tool not in FILE_TOOLS or full.startswith(TEMP):
                continue
        elif any(fnmatch.fnmatch(rel, pat) for pat in OWNERS.get(who, ())):
            continue
        return (f"{rel or path} is not a file the '{who}' agent may write (G10). "
                "Put the change in your hand-over instead.")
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
