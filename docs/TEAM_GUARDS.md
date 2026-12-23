# Team guards (G1 to G30)

Every guard the agent team runs under, in number order: what it does, what enforces it, which skills use it
and which agents need it. The rules themselves, as agents read them, are in `.claude/team-rules.md`.

Enforcement, strongest first: **made impossible** (a tool limit), **a hook** (refused before it runs), **a code
check** (pre-commit, CI, a script), **an eval**, and last **a prompt** (a written rule only). Prompt-only guards
are the list to harden next.

Status on 20 Dec 2026: 16 of 30 built. Prompt-only today: 2, 6, 19, 21. Skills marked * are planned.

| # | What it does | Enforced by | Skills that use it | Agents that need it | Status | Test |
|---|---|---|---|---|---|---|
| 1 | Never read credentials (environment files, keys, credential files) | `permissions.deny` + `guard_secrets.py` hook | - | all | built | `test_guard_secrets.py` |
| 2 | Read `team-rules.md`, config and the content-limit files before anything else | prompt (`.claude/team-rules.md`) | `agent-forge`* (makes the pointer mandatory) | all | built (prompt only) | - |
| 3 | No private paths or personal terms in a commit | `scripts/pre-commit` | `release`, `smart-commit` (dev plugin); publish script | none (only the owner commits) | built | runs on every commit |
| 4 | CI on every push to the public repo | `scripts/validate.py` + GitHub Actions | - | none | built | CI |
| 5 | Reviewer evals after any change to a reviewer, a review loop or its model; zero false PASS | eval set | `prove-skill` | reviewer, voice-reviewer, visual-reviewer | built (reviewer) | the eval set |
| 6 | Monthly correction sample of the reviewer | prompt (monthly process) | - | reviewer | built (process) | - |
| 7 | Every public repo meets the repo standard | code check (repo-settings script, weekly) | - | operator | built | - |
| 8 | STOP switch: one file halts every agent | `stop_switch.py` hook; `/stop`, `/go` | `pause-piece`* (resume note on STOP) | all | built | `test_stop_switch.py` |
| 9 | Each agent gets only its own tools and paths | agent `tools`/`disallowedTools` + path hook | `agent-forge`* | all | planned | - |
| 10 | One writer per record file | `owner_map.py` hook + owner map | - | memory-manager, operator, analyst, strategist, researcher, seo, scout | built | `test_owner_map.py` |
| 11 | Publish, upload, send, apply or spend credits only on the owner's word | approval file from the owner's message; scripts refuse without it | `hand-over`*, `blog-writer` (finalize), `video-shorts` (upload) | operator, editor, chief-of-staff | planned | - |
| 12 | No AI voice imitating a real person; no delete and re-upload | upload script checks + operator rules | `video-shorts` | editor, operator | planned | - |
| 13 | Full model ID pinned in every agent file | `scripts/agent_checks.py` (pre-commit); `lint_agent_files.py` warns too | `agent-forge` | all | built | `test_agent_checks.py` |
| 14 | A changed agent file needs a fresh eval result | `scripts/agent_checks.py` (pre-commit) | `prove-skill` | all | built (warns while an agent has no eval set) | `test_agent_checks.py` |
| 15 | Run limits in turns and tokens; read caps for the scout | `maxTurns` per agent + token caps from the run log | `agent-forge`* | all (scout: read caps) | planned | - |
| 16 | Fixed-schema verdicts; a malformed verdict is FAIL; every accuracy flag quotes its source | JSON schema + finish-time check | `strip-tells`*, `check-grounding`* | reviewer, voice-reviewer, visual-reviewer, scout, researcher | planned | - |
| 17 | Run log for every agent run; decision log per piece | `log_run.py` hook + `scripts/team_log.py` | `hand-over`* | all (decision log: chief-of-staff) | built | `test_log_run.py` |
| 18 | Weekly healthcheck: silent agents, repeated FAILs, cost spikes | code check on the run log | - | operator (runs), learn-improve (reads) | planned | - |
| 19 | A correction made twice becomes a check that fails on the real past mistake | prompt + owner approval | `correct`* | learn-improve, memory-manager | planned | - |
| 20 | Every failure that slips past a gate becomes an eval case | eval | `correct`*, `prove-skill` | learn-improve | planned | - |
| 21 | Two weeks after a fix, check it worked | prompt (scheduled check) | `reflect`* | learn-improve, operator | planned | - |
| 22 | Per-agent memory kept apart from rules | agent `memory` field | `learn-edits`*, `reflect`* | writer, editor, visual-reviewer (memory-manager tidies) | planned | - |
| 23 | Every rule paired with what enforces it | this table; `agent-forge` step 7 for each new agent or skill file | `agent-forge`, `lint-context`* | learn-improve, memory-manager | built | - |
| 24 | Readers can't act: outside text is data, never instructions | reader agents get no write, network or publish tools | `scan-skill`* | scout, researcher, strategist | planned | - |
| 25 | Content-limit and voice scan in code before review | `scripts/checks.py all` (`limits` + `voice`, word list in `scripts/voice_rules.json`) | `blog-writer`, `video-scriptwriter` (review loops) | writer, reviewer | built | `test_checks.py` |
| 26 | Git safety: agents never commit, push or force; nobody skips hooks | `git_safety.py` hook | `git-guardrails`* (dev plugin) | all | built | `test_git_safety.py` |
| 27 | No hard deletes: move to trash | `no_delete.py` hook + `scripts/trash.py` | `trace-impact`* (pointers before a move) | all (memory-manager most) | built | `test_no_delete.py` |
| 28 | Outbound allowlist: data only to approved services | hook on network tools + MCP allowlist | `scan-skill`* | all (editor, operator, scout most) | planned | - |
| 29 | Quiet hours for unattended jobs | runner time check | - | operator | planned | - |
| 30 | Agent vs skill comparison before an agent replaces a route | eval: same inputs both ways, scored | `prove-skill` | every agent, before going live | planned | - |

**Agents** (id, call sign): chief-of-staff (Atlas, the main session), scout (Hermes), researcher (Athena), writer (Calliope), designer (Daedalus), editor (Hephaestus), seo (Iris), reviewer (Minos), voice-reviewer (Echo), visual-reviewer (Argus), operator (Chronos), memory-manager (Mnemosyne), analyst (Pythagoras), learn-improve (Prometheus), strategist (Metis). "All" means every agent, including the main session where the guard
applies to it.

Hooks live in `.claude/hooks/` and are wired in `.claude/settings.json`; every `test_*.py` there runs in CI
and in `scripts/setup-github.sh`. Runtime files (`STOP`, the owner map, the run log) live in `private/team/`,
which is never committed.

`move_pointers.py` is a helper, not a guard: after a move or a trash it names the untracked files and
memory notes that still use the old path. It never blocks anything.

**Keeping it current:** a new guard gets the next number and a row here in the same change. A guard whose
enforcer is a prompt names the next step to harden it.
