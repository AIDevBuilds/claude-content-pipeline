"""Turns a thumbnail spec (JSON) into the options of render_thumbnail.py, so an agent that can only
write files can describe a thumbnail and a script can render it. Standard library only."""
import json
import sys
from pathlib import Path

KEYS = ("video", "tag", "prefix", "title", "highlight", "subtitle", "tools", "active-tool",
        "badge-number", "badge-label", "code", "bugline", "screenshot")


def expand(argv: list[str]) -> list[str]:
    """`--spec file.json` becomes ordinary options. Options typed next to it come last, so they win."""
    if "--spec" not in argv:
        return argv
    i = argv.index("--spec")
    if i + 1 >= len(argv):
        sys.exit("ERROR: --spec needs a file")
    path, out = Path(argv[i + 1]), []
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        sys.exit(f"ERROR: {path} is not valid JSON or can't be read: {exc}")
    for key, value in spec.items():
        name = key.replace("_", "-")
        if name not in KEYS:
            sys.exit(f"ERROR: {path}: '{key}' is not a thumbnail setting. Use: {', '.join(KEYS)}")
        value = ",".join(map(str, value)) if isinstance(value, list) else str(value)
        value = value.replace("\n", "\\n")
        out.append(f"--{name}={value}")
    return out + argv[:i] + argv[i + 2:]
