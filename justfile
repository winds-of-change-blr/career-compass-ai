# Career Compass AI task runner. Run `just` to list recipes.

set dotenv-load := true

export PYTHONPATH := "src"

default:
    @just --list

# One-shot developer setup: Python, dependencies, git hooks, .env
setup:
    uv python install
    uv sync --all-groups
    uv run pre-commit install
    git config commit.template .gitmessage
    @test -f .env || cp .env.example .env
    @mkdir -p data/raw data/processed data/synthetic
    @echo "Setup complete. Try: just test"

# Install or refresh dependencies
sync:
    uv sync --all-groups

# Run the test suite
test *args:
    uv run pytest {{args}}

# Lint and type-check
lint:
    uv run ruff check .
    uv run ruff format --check .
    @if [ -d src ]; then uv run mypy src; fi

# Auto-format and fix lint issues
fmt:
    uv run ruff format .
    uv run ruff check --fix .

# Lint plus tests, as CI would run them
check: lint test

# Run the CLI, e.g. `just run info`
run *args:
    uv run python -m career_compass.cli {{args}}

# Run all pre-commit hooks on every file
hooks:
    uv run pre-commit run --all-files

# Push this branch and open a PR to main with the PR template (add --web or --draft)
pr *args:
    #!/usr/bin/env bash
    set -euo pipefail
    command -v gh >/dev/null || { echo "gh CLI not found: https://cli.github.com"; exit 1; }
    branch="$(git branch --show-current)"
    if [ -z "$branch" ] || [ "$branch" = "main" ]; then
        echo "You're on '${branch:-detached HEAD}'. Create a feature branch first: git switch -c <type>/<short-name>"
        exit 1
    fi
    if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
        echo "Warning: you have uncommitted changes; they won't be in the PR."
    fi
    git fetch --quiet origin main
    ahead="$(git rev-list --count origin/main..HEAD)"
    if [ "$ahead" -eq 0 ]; then
        echo "No commits ahead of origin/main. Commit something first."
        exit 1
    fi
    existing="$(gh pr list --head "$branch" --state open --json url --jq '.[0].url')"
    git push -u origin "$branch"
    if [ -n "$existing" ]; then
        echo "PR already open, pushed new commits: $existing"
        exit 0
    fi
    title="$(git log -1 --format=%s)"
    if [ "$ahead" -gt 1 ]; then
        title="$(git log --reverse --format=%s origin/main..HEAD | head -1)"
    fi
    # Request both maintainers, minus the author (GitHub won't let you review your own PR).
    # (Written for macOS's bash 3.2: no ${x,,} and no empty arrays under set -u.)
    me="$(gh api user --jq .login | tr '[:upper:]' '[:lower:]')"
    reviewers=""
    for r in nirajkmr007 krishnaranjan92; do
        [ "$r" = "$me" ] || reviewers="${reviewers:+$reviewers,}$r"
    done
    gh pr create --base main --head "$branch" --title "$title" \
        --body-file .github/pull_request_template.md --assignee @me \
        ${reviewers:+--reviewer "$reviewers"} {{args}}

# Remove caches and build output
clean:
    rm -rf .pytest_cache .ruff_cache .mypy_cache .coverage htmlcov dist build
    find . -type d -name __pycache__ -prune -exec rm -rf {} +
