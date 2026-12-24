#!/usr/bin/env python3
"""Checks a JSON file against a schema in scripts/validation/schemas/. Knows only the few schema words listed below and refuses any other,
so a rule in a schema is never skipped in silence. Standard library only.

    python3 scripts/validation/schema_check.py scripts/validation/schemas/manifest.schema.json workspace/active/*/manifest.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

NOTES = {"$schema", "title", "description"}
KNOWN = {"type", "enum", "required", "properties", "additionalProperties", "items", "pattern"}
TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def is_type(value, name: str) -> bool:
    if name == "integer": return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, TYPES[name])


def problems(value, schema: dict, where: str = "") -> list[str]:
    """What is wrong with the value, in plain words. ValueError when the schema uses a word this script doesn't know."""
    if odd := set(schema) - NOTES - KNOWN: raise ValueError(f"unknown schema words: {', '.join(sorted(odd))}")
    here = where or "the file"
    if "enum" in schema and value not in schema["enum"]:
        return [f"{here} is {value!r}, allowed: {', '.join(map(str, schema['enum']))}"]
    if "type" in schema:
        names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if unknown := [n for n in names if n not in TYPES and n != "integer"]: raise ValueError(f"unknown type: {unknown[0]}")
        if not any(is_type(value, n) for n in names): return [f"{here} is {type(value).__name__}, not {' or '.join(names)}"]
    out = []
    if isinstance(value, str) and "pattern" in schema and not re.search(schema["pattern"], value):
        out.append(f"{here} is {value[:60]!r}, which doesn't fit {schema['pattern']}")
    if isinstance(value, list) and "items" in schema:
        for i, v in enumerate(value): out += problems(v, schema["items"], f"{where}[{i}]")
    if isinstance(value, dict):
        fields, rest = schema.get("properties", {}), schema.get("additionalProperties", True)
        out += [f"{where + '.' if where else ''}{k} is missing" for k in schema.get("required", []) if k not in value]
        for k, v in value.items():
            name = f"{where + '.' if where else ''}{k}"
            if k in fields: out += problems(v, fields[k], name)
            elif rest is False: out.append(f"{name} is not an allowed field")
            elif isinstance(rest, dict): out += problems(v, rest, name)
    return out


def main(argv: list[str]) -> int:
    if len(argv) < 2: print(__doc__); return 2
    schema, bad = json.loads(Path(argv[0]).read_text(encoding="utf-8")), 0
    for f in argv[1:]:
        try: found = problems(json.loads(Path(f).read_text(encoding="utf-8")), schema)
        except OSError as e: found = [str(e)]
        except json.JSONDecodeError as e: found = [f"not valid JSON: {e}"]
        for p in found: print(f"{f}: {p}")
        bad += bool(found)
    print(f"{len(argv) - 1} file(s), {bad} with problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
