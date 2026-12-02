# ADR-0002: Python 3.12, uv and pydantic data contracts

- Status: Proposed
- Date: 2026-11-30
- Deciders: Niraj, Krishna, Pritesh, Viganesh, Vishal
- Requirements: FR-15, NFR-06, NFR-07

## Context
We need one language for data engineering, AI logic and tests, a reproducible environment, and
machine-checked data contracts at every stage boundary.

## Options considered
1. Python with `uv`, pydantic v2 contracts, Typer CLI.
2. Python with pip and `requirements.txt`, dataclasses.
3. A low-code tool (n8n, Make) for flows plus Python for logic.

## Decision
Option 1. The repo is already set up with `uv`, `just`, ruff, mypy and pytest. Pydantic gives typed
validation errors we can turn into gate results, and JSON Schema export for documentation.

## Consequences
- Contracts double as G1 schema gates and as documentation.
- The spike's `requirements.txt` path is dropped (RAID I-01).
- Low-code would demo nicely but makes versioning, tests and lineage much harder to show.
