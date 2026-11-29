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

# Remove caches and build output
clean:
    rm -rf .pytest_cache .ruff_cache .mypy_cache .coverage htmlcov dist build
    find . -type d -name __pycache__ -prune -exec rm -rf {} +
