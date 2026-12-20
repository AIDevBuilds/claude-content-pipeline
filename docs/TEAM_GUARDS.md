# Team guards: every rule and what enforces it (G23)

The agent team's rules are listed in `.claude/team-rules.md`. This table pairs each guard with the strongest
thing that enforces it, in this order of preference: **made impossible** (a tool limit), **a hook** (refused
before it runs), **a code check** (pre-commit, CI, a script), **an eval**, and last **a prompt** (a written
rule only). Prompt-only rules are the list to harden next.

Status on 20 Dec 2026: 16 of 30 built. Prompt-only today: G2, G6, G19, G21.

| # | Rule | Kind | Enforced by | Status | Test |
|---|---|---|---|---|---|
| G1 | Never read credentials | hook + deny rules | `permissions.deny`, `guard_secrets.py` | built | `test_guard_secrets.py` |
| G2 | Read the shared rules first | prompt | `.claude/team-rules.md`; each agent file points to it (house standard, task 2.10) | built (prompt only) | - |
| G3 | No private paths or personal terms in commits | code check | `scripts/pre-commit` | built | pre-commit runs on every commit |
| G4 | CI on the public repo | code check | `scripts/validate.py`, GitHub Actions | built | CI |
| G5 | Reviewer evals after any reviewer, loop or model change | eval | eval set + zero false PASS bar | built | the eval set itself |
| G6 | Monthly correction sample of the reviewer | prompt | monthly process | built (process) | - |
| G7 | Repo standard on every public repo | code check | the owner's repo-settings script, weekly | built | - |
| G8 | STOP switch | hook | `stop_switch.py`; `/stop`, `/go` | built | `test_stop_switch.py` |
| G9 | Each agent gets only its own tools and paths | tool limit + hook | agent `tools`/`disallowedTools`; path hook | planned (agent files) | - |
| G10 | One writer per file | hook | `owner_map.py` + the owner map | built | `test_owner_map.py` |
| G11 | The owner's word gates publish, upload, send, spend | code check | approval file written only from the owner's message; scripts refuse without it | planned | - |
| G12 | No impersonating voice; no delete and re-upload | code check + prompt | upload script checks; operator rules | planned | - |
| G13 | Pinned models in agent files | code check | `scripts/agent_checks.py` via pre-commit | built | `test_agent_checks.py` |
| G14 | Eval gate on agent changes | code check | `scripts/agent_checks.py` via pre-commit (warning while an agent has no eval set) | built | `test_agent_checks.py` |
| G15 | Run limits in turns and tokens | tool limit + code check | `maxTurns` per agent; token caps from the run log | planned | - |
| G16 | Structured hand-offs; a malformed verdict is FAIL | code check | JSON schema + a SubagentStop check | planned | - |
| G17 | Run log and per-piece decision log | hook + code | `log_run.py`, `scripts/team_log.py` | built | `test_log_run.py` |
| G18 | Weekly healthcheck of runs | code check | reads the run log | planned | - |
| G19 | A repeated correction becomes a check that fails on the real past mistake | prompt + owner approval | `correct` skill (task 2.16) | planned | - |
| G20 | Every failure becomes an eval case | eval | added before the fix | planned | - |
| G21 | Two weeks after a fix, check it worked | prompt | scheduled check | planned | - |
| G22 | Per-agent memory, apart from rules | tool limit | agent `memory` field | planned | - |
| G23 | Every rule paired with its enforcer | doc | this table | built | - |
| G24 | Readers can't act | tool limit + hook | reader agents get no write, network or publish tools | planned | - |
| G25 | Content-limit scan in code | code check | `scripts/checks.py limits` before the Reviewer (called by the runner once it exists) | built | `test_checks.py` |
| G26 | Git safety | hook | `git_safety.py` | built | `test_git_safety.py` |
| G27 | No hard deletes | hook + code | `no_delete.py`, `scripts/trash.py` | built | `test_no_delete.py` |
| G28 | Outbound allowlist | hook | network tools + MCP allowlist | planned | - |
| G29 | Quiet hours for unattended jobs | code check | runner time check | planned | - |
| G30 | Agent vs skill comparison before an agent replaces a route | eval | same inputs both ways, scored | planned | - |

Hooks live in `.claude/hooks/` and are wired in `.claude/settings.json`; every `test_*.py` there runs in CI
and in `scripts/setup-github.sh`. Runtime files (`STOP`, the owner map, the run log) live in `private/team/`,
which is never committed.

**Keeping it current:** a new rule gets a row here in the same change, with its enforcer. A rule whose
enforcer is "prompt" names the next step to harden it.
