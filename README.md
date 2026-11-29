# Career Compass AI

An AI-driven Learning & Development pipeline, built for BITS Pilani M.Tech WILP, Architecting AI Systems, Assignment 1.

## Quick start

You need Python 3.9+ and git. Everything else gets installed for you.

```bash
git clone https://github.com/winds-of-change-blr/career-compass-ai.git
cd career-compass-ai
python3 setup.py
```

`setup.py` installs [uv](https://docs.astral.sh/uv/) and [just](https://just.systems/) if they're missing and then runs `just setup`. That recipe installs the pinned Python version, creates `.venv`, installs all dependencies, sets up the pre-commit hooks and creates `.env` from `.env.example`.

If you already have `uv` and `just`, run `just setup` directly.

## Everyday commands

| Command | What it does |
| --- | --- |
| `just` | List all recipes |
| `just test` | Run the tests |
| `just lint` | Ruff lint and format check, plus mypy |
| `just fmt` | Auto-format and fix lint issues |
| `just check` | Lint and tests together |
| `just run info` | Run the CLI |
| `just pr` | Push your branch and open a PR to `main` with the PR template (`just pr --web` to edit in the browser, `just pr --draft` for a draft) |
| `just clean` | Remove caches |

Commits follow [Conventional Commits](https://www.conventionalcommits.org), for example `feat(scheduling): add weekly capacity constraint`. `just setup` makes `.gitmessage` your commit template for this repo, and a commit-msg hook rejects messages that don't match the format.

Add a dependency with `uv add <pkg>`, or `uv add --dev <pkg>` for a dev-only one.

## Layout

```
src/career_compass/
  ingestion/       load and normalise raw learner, role and skills data
  quality_gates/   checks between stages
  feature_store/   derived learner and skill-gap features
  generation/      learning plan and rubric generation
  scheduling/      schedule engine
  orchestration/   end-to-end pipeline wiring
  config.py        settings (env vars prefixed CC_)
  cli.py           command-line entry point
tests/             pytest suite
data/synthetic/    synthetic datasets for the 4 cases (committed)
data/raw, data/processed   local working data (git-ignored)
docs/architecture/ diagrams and design notes
docs/report/       assignment report sources
notebooks/         exploration and demos
scripts/           one-off utilities
```
