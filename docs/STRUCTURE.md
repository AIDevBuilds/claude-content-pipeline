# Where everything is

🔒 = gitignored. It stays on your machine and is never on GitHub.

## Find it fast

| You are looking for | It is in |
|---|---|
| What you are working on now | `content/active/<type>-<slug>/` 🔒 |
| Something written but not used | `content/parked/<type>-<slug>/` 🔒 |
| Something already published | `content/published/<type>/<date>-<slug>/` 🔒 |
| A list of every piece, with links | `content/index.md` 🔒, written by `scripts/content_index.py`, never by hand |
| Research, templates, files for readers | `content/library/` 🔒 |
| Lessons, targets and logs | `content/tracking/` 🔒 |
| A rule that must hold | `.claude/rules/` |
| The steps for a post, article, newsletter, Short or long video | `.claude/playbooks/` |
| Who does a job | `.claude/agents/` |
| How a job is done | `.claude/skills/<skill>/SKILL.md` |
| What enforces a rule | `.claude/hooks/` and `scripts/`; the full list is [TEAM_GUARDS.md](TEAM_GUARDS.md) |
| The allowed fields of a data file | `schemas/` |
| Tests of hooks and scripts | `tests/` |
| Tests of the reviewer and of skills | `evals/` |
| Guides for people | `docs/` |
| Brand, author and channels | `config.json` 🔒, copied from `config.example.json` |
| Your own rule files and notes | `private/` 🔒 |

## The folders

```text
claude-content-pipeline/
├── CLAUDE.md                what this is, the hard rules, where to look
├── config.example.json      copy it to config.json 🔒
├── setup.sh  requirements.txt
├── .claude/
│   ├── settings.json        permissions and hook wiring
│   ├── rules/               WHAT MUST HOLD
│   │   ├── core.md              loaded in every session
│   │   ├── content/             voice, titles and first lines, images
│   │   └── engineering/         Python, skill and agent files
│   ├── playbooks/           WHAT HAPPENS, IN ORDER
│   │   ├── common.md            roles, review loop, approvals, filing
│   │   ├── post.md  article.md  newsletter.md  short.md  long-video.md
│   │   └── hand-over.md         how a finished piece is shown to you
│   ├── agents/              WHO DOES IT
│   ├── skills/              HOW TO DO IT
│   ├── hooks/               WHAT ENFORCES IT
│   └── commands/            stop.md and go.md: halt the agents, let them run again
├── schemas/                 allowed fields of record.json and of the file-owner map
├── scripts/                 checks, approvals, lists, logs, trash
├── tests/                   hooks/ and scripts/
├── evals/                   test cases for the reviewer and for skills
├── docs/                    guides for people
├── content/ 🔒
│   ├── index.md             list of every piece
│   ├── active/              in work
│   ├── parked/              written, not used
│   ├── published/           articles/ newsletters/ shorts/ videos/ x/ linkedin/
│   ├── library/             research, templates, downloads
│   ├── tracking/            lessons, targets, logs
│   └── .cache/              render scratch, safe to delete
└── private/ 🔒
```

A new clone has no folders inside `content/` yet; they appear with the first piece.

## Inside one piece

Every piece has one folder, and everything that belongs to it stays there.

| File | What | Post | Article | Short |
|---|---|---|---|---|
| `record.json` | type, number, status, date, link, target, related pieces; fields in `schemas/record.schema.json` | ✓ | ✓ | ✓ |
| `brief.md` | idea, angle, target | ✓ | ✓ | ✓ |
| `progress.md` | which step is finished | ✓ | ✓ | ✓ |
| `approved.md`, `posted.md` | what you approved, what went live | ✓ | ✓ | |
| `seo-and-publish.md`, `medium.html` | publishing details | | ✓ | |
| `images/` | final images | ✓ | ✓ | |
| `<slug>.mp4`, `.mp3`, `.json`, `.words.json`, `.script.md`, `.upload.md`, `-thumb.png` | video, voice, render settings, texts | | | ✓ |
| `work/` | outline, research brief, review log, drafts, takes | ✓ | ✓ | ✓ |

- A piece moves once: from `active/` to `published/` or `parked/`. It is moved, not copied.
- While active, the type is in the folder name (`short-<slug>`). Once published, it is in the parent folder, and the
  name starts with the day it went out.
- A Short's number is in `record.json`, not in the folder name.
- A fact nobody knows is `null` in `record.json`, never a guess.
- `python3 scripts/content_index.py --check` names every folder whose record is missing or wrong.

How a piece gets filed: "After the owner says done" in [common.md](../.claude/playbooks/common.md).
