# Team guards (G1 to G30)

Every guard the agent team runs under, in number order: what it does, what enforces it, which skills use it
and which agents need it. The rules themselves, as agents read them, are in `.claude/rules/core.md`.

Enforcement, strongest first: **made impossible** (a tool limit), **a hook** (refused before it runs), **a code
check** (pre-commit, CI, a script), **an eval**, and last **a prompt** (a written rule only). Prompt-only guards
are the list to harden next.

Status on 23 Dec 2026: 16 of 30 built. Prompt-only today: 2, 6, 19, 21.

| # | What it does | Enforced by | Skills that use it | Agents that need it | Status | Test |
|---|---|---|---|---|---|---|
| 1 | Never read credentials (environment files, keys, credential files) | `permissions.deny` + `guard_secrets.py` hook | - | all | built | `test_guard_secrets.py` |
| 2 | Read `core.md`, config and the content-limit files before anything else | prompt (`.claude/rules/core.md`) | `agent-forge` (makes the pointer mandatory) | all | built (prompt only) | - |
| 3 | No private paths or personal terms in a commit | `scripts/pre-commit` | `release`, `smart-commit` (dev plugin); publish script | none (only the owner commits) | built | runs on every commit |
| 4 | CI on every push to the public repo | `scripts/validation/validate.py` + GitHub Actions | - | none | built | CI |
| 5 | Reviewer evals after any change to a reviewer, a review loop or its model; zero false PASS | eval set | `prove-skill` | reviewer, voice-reviewer, visual-reviewer | built (reviewer) | the eval set |
| 6 | Monthly correction sample of the reviewer | prompt (monthly process) | - | reviewer | built (process) | - |
| 7 | Every public repo meets the repo standard | code check (repo-settings script, weekly) | - | operator | built | - |
| 8 | STOP switch: one file halts every agent | `stop_switch.py` hook; `/stop`, `/go` | - | all | built | `test_stop_switch.py` |
| 9 | Each agent gets only its own tools and paths | agent `tools`/`disallowedTools` + path hook | `agent-forge` | all | planned | - |
| 10 | Agents write only their own files | `owner_map.py` hook, refused by default | - | scout, researcher, writer, designer, editor, strategist | built | `test_owner_map.py` |
| 11 | Publish, upload, send, apply or spend credits only on the owner's word | `scripts/pipeline/approve.py` reads the yes from what the owner typed; `approval_gate.py` hook refuses voice credits, an upload script calls `need_upload`. A month plan counts only while it is the file that was approved. Sending and applying: no tool for it | `video-shorts` (voice, upload), `blog-writer` (finalize) | operator, editor, chief-of-staff | built for voice, upload and the month plan | `test_approval_gate.py` |
| 12 | No AI voice imitating a real person; no delete and re-upload | the hook lets only text to speech through, no voice cloning; the upload script refuses a piece that has an upload result. Which voice is used: prompt only | `video-shorts` | editor, operator | part | `test_approval_gate.py` |
| 13 | Full model ID pinned in every agent file | `scripts/validation/agent_checks.py` (pre-commit); `lint_agent_files.py` warns too | `agent-forge` | all | built | `test_agent_checks.py` |
| 14 | A changed agent file needs a fresh eval result | `scripts/validation/agent_checks.py` (pre-commit) | `prove-skill` | all | built (warns while an agent has no eval set) | `test_agent_checks.py` |
| 15 | Run limits in turns and tokens; read caps for the scout | `maxTurns` per agent + token caps from the run log | `agent-forge` | all (scout: read caps) | planned | - |
| 16 | Fixed-schema verdicts; a malformed verdict is FAIL; every accuracy flag quotes its source | JSON schema + finish-time check | - | reviewer, voice-reviewer, visual-reviewer, scout, researcher | planned | - |
| 17 | Run log for every agent run; decision log per piece | `log_run.py` hook + `scripts/reporting/team_log.py` | - | all (decision log: chief-of-staff) | built | `test_log_run.py` |
| 18 | Weekly healthcheck: silent agents, repeated FAILs, runs that never finished, usage spikes | `scripts/reporting/team_log.py health` on the run log and the local agent records | - | operator (runs), learn-improve (reads) | built; fails show as missing until runs record a result | `test_log_run.py` |
| 19 | A correction made twice becomes a check that fails on the real past mistake | `scripts/pipeline/lessons.py`: no change without the owner's yes, a named proof and evidence; one change at a time. Finding the repeat: `learn-improve` step 5, prompt | - | learn-improve, memory-manager | built | `test_lessons.py` |
| 20 | Every failure that slips past a gate becomes an eval case | `learn-improve` step 6 lists the case; the owner labels it | `prove-skill` | learn-improve | drafted, prompt only | - |
| 21 | Two weeks after a fix, check it worked | `scripts/pipeline/lessons.py list` names each change that is due, also in the weekly report | - | learn-improve, operator | built | `test_lessons.py` |
| 22 | Per-agent memory kept apart from rules | agent `memory` field | - | writer, editor, visual-reviewer (memory-manager tidies) | planned | - |
| 23 | Every rule paired with what enforces it | this table; `agent-forge` step 7 for each new agent or skill file | `agent-forge` | learn-improve, memory-manager | built | - |
| 24 | Readers can't act: outside text is data, never instructions | reader agents get no write, network or publish tools | - | scout, researcher, strategist | planned | - |
| 25 | Content-limit and voice scan in code before review, plus length, footer, open markers, copied text, links, and numbers on images | `scripts/validation/checks.py`: `all` (`limits` + `voice`, word list in `scripts/voice_rules.json`), `piece`, `image`, `links` | `blog-writer`, `video-scriptwriter` (review loops) | writer, reviewer | built | `test_checks.py`, `test_piece_checks.py` |
| 26 | Git safety: agents never commit, push or force; nobody skips hooks | `git_safety.py` hook | `git-safety` (dev plugin) | all | built | `test_git_safety.py` |
| 27 | No hard deletes: move to trash | `no_delete.py` hook + `scripts/file-management/trash.py` | - | all (memory-manager most) | built | `test_no_delete.py` |
| 28 | Outbound allowlist: data only to approved services | hook on network tools + MCP allowlist | - | all (editor, operator, scout most) | planned | - |
| 29 | Quiet hours for unattended jobs | runner time check | - | operator | planned | - |
| 30 | Agent vs skill comparison before an agent replaces a route | eval: same inputs both ways, scored | `prove-skill` | every agent, before going live | planned | - |
| 31 | A Short's take has the approved words; no text outside its card; no relabelled old Short | `video-shorts/scripts/check_short.py`: `voice`, `same`, `frames` | `video-shorts` | editor, voice-reviewer, visual-reviewer | built | `test_check_short.py` |

**Agents** (id, call sign): chief-of-staff (Atlas, the main session), scout (Hermes), researcher (Athena), writer (Calliope), designer (Daedalus), editor (Hephaestus), seo (Iris), reviewer (Minos), voice-reviewer (Echo), visual-reviewer (Argus), operator (Chronos), memory-manager (Mnemosyne), analyst (Pythagoras), learn-improve (Prometheus), strategist (Metis). "All" means every agent, including the main session where the guard
applies to it.

Hooks live in `.claude/hooks/` and are wired in `.claude/settings.json`; their tests in `tests/hooks/`, and those of the scripts in `tests/scripts/`, run in CI.
Runtime files (`STOP`, the run log) live in `config/`,
which is never committed.

`move_pointers.py` is a helper, not a guard: after a move or a trash it names the untracked files and
memory notes that still use the old path. It never blocks anything.

**Keeping it current:** a new guard gets the next number and a row here in the same change. A guard whose
enforcer is a prompt names the next step to harden it.
