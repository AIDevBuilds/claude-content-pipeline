# Contributing

Thanks for taking a look. Bug reports, ideas and pull requests are welcome.

## Before you start

- For a bug or an idea, open an [issue](https://github.com/AIDevBuilds/claude-content-pipeline/issues) first if the
  change is more than a small fix. That way nobody writes code that doesn't fit.
- For a security problem, don't open an issue. Follow [SECURITY.md](SECURITY.md).
- [README.md](README.md#where-things-live) shows where everything is, and [CLAUDE.md](CLAUDE.md) holds the rules the agents follow.

## Set up

```bash
./setup.sh
ln -sf ../../scripts/pre-commit .git/hooks/pre-commit
```

The first command creates `.venv`; you add your own `config.json`. The second installs the commit guard, which refuses
private files and personal terms.

## Make a change

1. Fork the repository and create a branch from `main`.
2. Keep it small: one topic per pull request.
3. Add a line to [CHANGELOG.md](CHANGELOG.md) under "Unreleased" if users will notice the change.
4. Run the checks below.
5. Open a pull request and say what changed and why.

A pull request is merged when both CI checks pass and the maintainer approves it. Nobody pushes to `main` directly.

## Run the checks

```bash
.venv/bin/python scripts/validation/validate.py
for t in tests/*/test_*.py .claude/skills/*/scripts/test_*.py; do .venv/bin/python "$t" || break; done
python3 .claude/skills/agent-forge/scripts/lint_agent_files.py
```

The Shorts tests also need `ffmpeg`.

| You change | Also do this |
|---|---|
| A script or a hook | Add or update its test in `tests/` |
| An agent | Name a full model ID. If it has test cases in `evals/`, run them: the commit guard asks for a fresh result |
| A skill | Keep its folder self-contained, so it still works when copied to another project |
| A data file's fields | Update its schema in `scripts/validation/schemas/` |

## What not to include

- Keys, passwords or personal data.
- Your own `config.json`, or anything from `workspace/`, `knowledge/`, `config/`, `observability/` or `logs/`.
- Code, text or images you don't have the right to share, for example from your employer or a client.

## Licence

By contributing you agree that your contribution is released under the [MIT licence](LICENSE) of this repository.
