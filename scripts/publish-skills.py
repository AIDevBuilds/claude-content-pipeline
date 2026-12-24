#!/usr/bin/env python3
"""Copy shared skills from this repo to the storefront marketplace, one way.

Shared skills are written, tested and reviewed here, next to their evals and hooks.
The storefront (storefrontRepo in scripts/publish-skills.json) only receives a stamped
copy: every SKILL.md gets a line saying where its source lives, and each plugin gets
a .published.json manifest with the source commit and a hash of every file. The
storefront's CI re-runs this script with --check at that commit and refuses a pull
request whose files differ, so a hand-edit there fails and the fix comes back here.

    python3 scripts/publish-skills.py                       # dry run, every plugin: show the diff
    python3 scripts/publish-skills.py --plugin agent-kit    # dry run, one plugin
    python3 scripts/publish-skills.py --plugin agent-kit --apply
        # write the copy on a publish/ branch in the storefront clone, commit, push, open a PR
    python3 scripts/publish-skills.py --check <storefront dir>
        # CI: regenerate every stamped plugin from this checkout and compare; exit 1 on a difference

Rules: the source must be committed (and, for --apply, pushed), so the stamped commit
really holds what was copied. Plugins are taken from the map; a plugin whose skill
list is empty is skipped. Standard library only.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MAP_FILE = REPO / "scripts" / "publish-skills.json"
SKILLS_DIR = Path(".claude") / "skills"
SKIP = {"__pycache__", ".DS_Store", "node_modules", ".venv"}
MANIFEST = ".published.json"
STAMP_RE = re.compile(r"^<!-- Generated from .* by scripts/publish-skills\.py\. .*-->\n", re.M)
# Shelf skills must work in any project: no pipeline config, venv or browser.
PIPELINE_ONLY = re.compile(r"config\.json|\.venv/|playwright|blog-data/|video-data/|\b(?:content|workspace)/(?:active|parked|published|planning|shared|social|backlog|tracking|\.cache)|private/")


def git(*args: str, cwd: Path = REPO, check: bool = True) -> str:
    run = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and run.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed in {cwd}:\n{run.stderr.strip()}")
    return run.stdout.strip()


def source_repo() -> str:
    url = git("remote", "get-url", "origin", check=False)
    m = re.search(r"github\.com[:/]([^/]+/[^/.]+)", url)
    return m.group(1) if m else REPO.name


def stamp_line(src_repo: str, skill: str, commit: str) -> str:
    return (f"<!-- Generated from {src_repo} ({SKILLS_DIR / skill}, commit {commit[:12]}) by "
            f"scripts/publish-skills.py. Edit it there; CI rejects changes made here. -->\n")


def add_stamp(text: str, line: str) -> str:
    """Put the stamp right after the YAML frontmatter, which must stay first."""
    text = STAMP_RE.sub("", text)
    m = re.match(r"---\n.*?\n---\n", text, re.S)
    if not m:
        return line + text
    return text[:m.end()] + line + text[m.end():]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build(name: str, spec: dict, commit: str, src_repo: str, out: Path) -> list[str]:
    """Write plugins/<name>/ for one plugin into out. Returns warnings."""
    warnings: list[str] = []
    root = out / "plugins" / name
    if root.exists():
        shutil.rmtree(root)
    (root / ".claude-plugin").mkdir(parents=True)
    for skill in spec["skills"]:
        src = REPO / SKILLS_DIR / skill
        if not (src / "SKILL.md").is_file():
            sys.exit(f"{name}: skill '{skill}' has no {SKILLS_DIR / skill / 'SKILL.md'}")
        for f in sorted(p for p in src.rglob("*") if p.is_file()):
            rel = f.relative_to(src)
            if SKIP.intersection(rel.parts):
                continue
            dest = root / "skills" / skill / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            data = f.read_bytes()
            if f.suffix == ".md":
                text = data.decode("utf-8")
                if PIPELINE_ONLY.search(text):
                    warnings.append(f"{name}/{skill}/{rel}: mentions a pipeline-only path "
                                    f"({PIPELINE_ONLY.search(text).group(0)}); shelf skills must work anywhere")
                if f.name == "SKILL.md":
                    text = add_stamp(text, stamp_line(src_repo, skill, commit))
                data = text.encode("utf-8")
            dest.write_bytes(data)
            dest.chmod(f.stat().st_mode & 0o777)
    plugin = {
        "name": name,
        "version": spec["version"],
        "description": spec["description"],
        "author": {"name": src_repo.split("/")[0]},
        "repository": f"https://github.com/{src_repo}",
        "license": "MIT",
    }
    (root / ".claude-plugin" / "plugin.json").write_text(json.dumps(plugin, indent=2) + "\n")
    files = {str(p.relative_to(root)): sha256(p.read_bytes())
             for p in sorted(root.rglob("*")) if p.is_file()}
    manifest = {"sourceRepo": src_repo, "sourceCommit": commit, "files": files}
    (root / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n")
    return warnings


def tree(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes()
            for p in sorted(root.rglob("*")) if p.is_file() and not SKIP.intersection(p.parts)}


def diff(old_root: Path, new_root: Path, verbose: bool = True) -> list[str]:
    old, new = tree(old_root) if old_root.exists() else {}, tree(new_root)
    changes = []
    for rel in sorted(set(old) | set(new)):
        if rel == MANIFEST and rel in old and rel in new:
            # The manifest always changes with the commit; report it only with other changes.
            continue
        a, b = old.get(rel), new.get(rel)
        if a == b:
            continue
        kind = "added" if a is None else "removed" if b is None else "changed"
        changes.append(f"{kind}: {rel}")
        if verbose and a is not None and b is not None:
            try:
                sys.stdout.writelines(difflib.unified_diff(
                    a.decode().splitlines(True), b.decode().splitlines(True),
                    f"storefront/{rel}", f"new/{rel}", n=2))
            except UnicodeDecodeError:
                pass
    return changes


def source_clean(skills: list[str]) -> None:
    paths = [str(SKILLS_DIR / s) for s in skills]
    dirty = git("status", "--porcelain", "--", *paths, str(MAP_FILE.relative_to(REPO)))
    if dirty:
        sys.exit("Commit these first, so the stamped commit holds what is copied:\n" + dirty)


def check(storefront: Path, cfg: dict, only: str | None = None) -> int:
    """CI: every stamped plugin in the storefront must equal a fresh build from this checkout."""
    src_repo, commit, bad = source_repo(), git("rev-parse", "HEAD"), 0
    stamped = sorted(p.parent for p in (storefront / "plugins").glob(f"*/{MANIFEST}"))
    if only:
        stamped = [r for r in stamped if r.name == only]
    for name in cfg["plugins"]:
        root = storefront / "plugins" / name
        if (not only or name == only) and root.is_dir() and not (root / MANIFEST).is_file():
            print(f"{name}: copied plugin without {MANIFEST}; only scripts/publish-skills.py may write it")
            bad += 1
    for root in stamped:
        name = root.name
        manifest = json.loads((root / MANIFEST).read_text())
        if manifest.get("sourceCommit") != commit:
            print(f"{name}: stamped from {manifest.get('sourceCommit')}, this checkout is {commit}")
            bad += 1
            continue
        spec = cfg["plugins"].get(name)
        if not spec:
            print(f"{name}: has a manifest but is not in {MAP_FILE.name} at that commit")
            bad += 1
            continue
        with tempfile.TemporaryDirectory() as tmp:
            build(name, spec, commit, manifest.get("sourceRepo", src_repo), Path(tmp))
            changes = diff(Path(tmp) / "plugins" / name, root, verbose=False)
            if (root / MANIFEST).read_bytes() != (Path(tmp) / "plugins" / name / MANIFEST).read_bytes():
                changes.append(f"changed: {MANIFEST}")
        if changes:
            print(f"{name}: differs from scripts/publish-skills.py output (edit the source in {src_repo}):")
            print("  " + "\n  ".join(changes))
            bad += 1
        else:
            print(f"{name}: matches {src_repo}@{commit[:12]}")
    if not stamped:
        print("no stamped plugins found")
    return 1 if bad else 0


def apply(name: str, storefront: Path, built: Path, commit: str, cfg: dict) -> None:
    if git("status", "--porcelain", cwd=storefront):
        sys.exit(f"{storefront} has uncommitted changes; clean it first")
    if not git("branch", "-r", "--contains", commit, check=False):
        sys.exit(f"commit {commit[:12]} is not pushed here yet; CI checks it out, so push it first")
    git("fetch", "-q", "origin", cwd=storefront)
    branch = f"publish/{name}-{commit[:7]}"
    git("switch", "-q", "-C", branch, "origin/main", cwd=storefront)
    dest = storefront / "plugins" / name
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(built / "plugins" / name, dest)
    mp = storefront / ".claude-plugin" / "marketplace.json"
    market = json.loads(mp.read_text())
    entry = {"name": name, "source": f"./plugins/{name}", "description": cfg["plugins"][name]["description"],
             "version": cfg["plugins"][name]["version"]}
    market["plugins"] = [p for p in market.get("plugins", []) if p.get("name") != name] + [entry]
    mp.write_text(json.dumps(market, indent=2) + "\n")
    git("add", "-A", cwd=storefront)
    if not git("status", "--porcelain", cwd=storefront):
        print("nothing to publish: the storefront already matches")
        return
    src_repo = source_repo()
    msg = (f"Publish {name} {cfg['plugins'][name]['version']} from {src_repo}@{commit[:12]}\n\n"
           f"Generated by scripts/publish-skills.py in {src_repo}. Do not edit these files here.")
    git("commit", "-q", "-m", msg, cwd=storefront)
    git("push", "-q", "-u", "origin", branch, cwd=storefront)
    body = (f"Copy of `{name}` from {src_repo} at {commit[:12]}, generated by `scripts/publish-skills.py`.\n\n"
            "CI regenerates it from that commit and fails on any difference.")
    run = subprocess.run(["gh", "pr", "create", "--head", branch, "--base", "main",
                          "--title", f"Publish {name} {cfg['plugins'][name]['version']}", "--body", body],
                         cwd=storefront, capture_output=True, text=True)
    print(run.stdout.strip() or run.stderr.strip())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--plugin", help="publish one plugin (default: every plugin with skills)")
    ap.add_argument("--storefront", type=Path, help="storefront clone (default: storefrontPath in the map)")
    ap.add_argument("--map", type=Path, default=MAP_FILE, help=argparse.SUPPRESS)
    ap.add_argument("--apply", action="store_true", help="write, commit, push and open a PR in the storefront")
    ap.add_argument("--check", type=Path, metavar="DIR", help="CI mode: compare DIR's stamped plugins")
    args = ap.parse_args()

    cfg = json.loads(args.map.read_text())
    if args.check:
        return check(args.check.resolve(), cfg, args.plugin)

    storefront = (args.storefront or (REPO / cfg["storefrontPath"])).expanduser().resolve()
    names = [args.plugin] if args.plugin else [n for n, s in cfg["plugins"].items() if s["skills"]]
    if args.plugin and args.plugin not in cfg["plugins"]:
        sys.exit(f"unknown plugin '{args.plugin}'; known: {', '.join(cfg['plugins'])}")
    if not names:
        print("no plugin lists any skills yet; nothing to publish")
        return 0
    if args.apply and len(names) != 1:
        sys.exit("--apply publishes one plugin at a time: add --plugin NAME")

    commit, src_repo = git("rev-parse", "HEAD"), source_repo()
    for name in names:
        spec = cfg["plugins"][name]
        if not spec["skills"]:
            print(f"{name}: no skills listed, skipped")
            continue
        source_clean(spec["skills"])
        with tempfile.TemporaryDirectory() as tmp:
            warnings = build(name, spec, commit, src_repo, Path(tmp))
            for w in warnings:
                print("warning:", w, file=sys.stderr)
            print(f"== {name} {spec['version']} ({', '.join(spec['skills'])}) from {commit[:12]}")
            changes = diff(storefront / "plugins" / name, Path(tmp) / "plugins" / name)
            print("\n".join(changes) if changes else "no changes")
            if args.apply:
                apply(name, storefront, Path(tmp), commit, cfg)
            else:
                print("(dry run: nothing written; add --apply to open the PR)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
