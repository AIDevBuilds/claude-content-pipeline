# Security policy

## Report a vulnerability

Please report security problems privately. Do not open a public issue.

1. Open the repository's [Security tab](https://github.com/AIDevBuilds/claude-content-pipeline/security).
2. Choose **Report a vulnerability**.

That creates a private report that only the maintainer can read.

## What counts here

This repository runs AI agents on your own machine, so these matter most:

- A way around a guard in `.claude/hooks/` or `scripts/pre-commit`: reading a key file, deleting for good, committing a
  private file, or publishing or spending without the owner's approval.
- Text from a web page or a file that makes an agent do something its rules forbid.
- A key, token or password in the repository or its history. Please don't use or share it.

[TEAM_GUARDS.md](TEAM_GUARDS.md) lists every guard. The guards lower the risk; they are not a sandbox.

## Supported versions

Only the latest commit on `main` receives fixes.

## What to expect

Every report is read and answered when possible. This is a personal project, so there is no fixed response time.
