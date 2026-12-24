#!/usr/bin/env python3
"""
PreToolUse guard (G11): voice credits and uploads only on the owner's recorded word.

  - Voice service (ElevenLabs connector): making speech needs an approval by scripts/pipeline/approve.py that holds these exact words, at most
    three takes. Transcribing needs any open voice approval. Free look-ups pass. Every other tool of the service is refused, because it
    may cost credits: add it to FREE below if it doesn't.
  - Agents never spend, upload or approve, also with an approval: the chat does.
  - Nobody writes into logs/approvals/ by hand: only scripts/pipeline/approve.py does.

The upload script checks its own approval before it sends anything. If this guard can't decide, it refuses.
Contract: hook payload as JSON on stdin, a decision as JSON on stdout, exit 0. Nothing printed = no opinion.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "scripts" / "pipeline"))
sys.dont_write_bytecode = True
from hooklib import agent_type, deny, project_dir, read_payload, rel_path  # noqa: E402
from owner_map import FILE_TOOLS, written_paths  # noqa: E402

VOICE = re.compile(r"^mcp__.*eleven_?labs.*__(\w+?)$", re.I)
FREE = {"creative_list_voices", "creative_get_flow_run_status", "creative_create_flow", "creative_add_flow_asset_node", "account_get_usage",
        "creative_create_asset_upload", "creative_finalize_asset_upload", "creative_attach_reference_file"}
APPROVALS = "logs/approvals"
UPLOAD = re.compile(r"\bupload[\w-]*\.py\b.*\s--upload\b", re.S)
APPROVE = re.compile(r"\bapprove\.py\b|\blessons\.py\s+(?!list)")


def decide(payload: dict, root: Path | None = None) -> str | None:
    import approve
    tool, tin = payload.get("tool_name", ""), payload.get("tool_input") or {}
    base, who = root or project_dir(payload), agent_type(payload)

    m = VOICE.match(tool)
    if m:
        name = m[1]
        if name in FREE: return None
        if who: return "Agents don't spend voice credits. Return your settings; the chat makes the take after the owner's approval (G11)."
        try:
            if name == "creative_generate_speech":
                approve.take(base, str(tin.get("prompt") or tin.get("text") or ""), max(1, int(tin.get("generations_count") or 1)))
                return None
            if name == "creative_transcribe_audio":
                return None if approve.voice_open(base) else "Transcribing costs credits, and no voice approval is open (G11). Ask the owner: scripts/pipeline/approve.py ask voice <script>."
        except approve.Refused as e:
            return f"Voice credits (G11): {e}."
        return f"{name} may cost credits and is not on the list of free tools (G11). Ask the owner."

    if tool == "Bash" and who:
        cmd = tin.get("command", "")
        if UPLOAD.search(cmd): return "Agents don't upload. The chat runs the upload after the owner's approval (G11)."
        if APPROVE.search(cmd): return "Agents don't ask for or record approvals, and don't change rules. Say in your hand-over what needs one (G11)."
    if tool in FILE_TOOLS or tool == "Bash":
        for path in written_paths(tool, tin):
            rel = rel_path(path, base)
            if rel and (rel == APPROVALS or rel.startswith(APPROVALS + "/")):
                return "Approvals are written only by scripts/pipeline/approve.py, from what the owner typed (G11)."
    return None


def main() -> int:
    payload = read_payload()
    try:
        why = decide(payload) if payload is not None else "the approval guard got no readable input."
    except Exception as e:  # a broken guard must not let credits through
        voice = VOICE.match((payload or {}).get("tool_name", ""))
        if not voice or voice[1] in FREE:
            print(f"approval_gate.py failed: {e}", file=sys.stderr)
            return 0
        why = f"the approval guard failed ({type(e).__name__}: {e}), so nothing is spent."
    if why:
        deny(why)
    return 0


if __name__ == "__main__":
    sys.exit(main())
