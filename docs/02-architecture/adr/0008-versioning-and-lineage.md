# ADR-0008: Versioning by git plus content hashes and a run manifest

- Status: Proposed
- Date: 2026-11-30
- Deciders: Niraj, Krishna, Pritesh, Viganesh, Vishal
- Requirements: FR-36, NFR-01, NFR-03

## Context
We must version datasets, feature definitions, gate and scoring rules, prompts and plans, and
support reproduction and rollback.

## Options considered
1. Git for code and config (rules, registry, prompts, catalogue); SHA-256 content hashes for data; a run manifest; immutable plan versions in OLTP; OpenLineage-style lineage events.
2. DVC for data plus MLflow for runs.
3. lakeFS or Delta time travel.

## Decision
Option 1. Synthetic data is small and lives in git. Every run writes `manifest.json` with
`run_id = hash(input hashes, versions, as_of)`, so identical inputs give an identical run ID.
Plans are versioned rows; rollback re-activates an earlier version and records that as a new event.

## Consequences
- No extra tooling to install or explain.
- We describe DVC or lakeFS and MLflow as the production path for large data and model training.
