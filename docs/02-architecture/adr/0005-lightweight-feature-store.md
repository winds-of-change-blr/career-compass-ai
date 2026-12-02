# ADR-0005: Lightweight in-repo feature store

- Status: Proposed
- Date: 2026-11-30
- Deciders: Niraj, Krishna, Pritesh, Viganesh, Vishal
- Requirements: FR-27, AIR-01, AIR-02

## Context
We need a feature registry, consistent offline and online retrieval, point-in-time correctness
and a visible skew check. The marks are for the safeguards and the consistency, not the product used.

## Options considered
1. Feast with a local provider (offline file source, SQLite online store).
2. Custom: `registry.yaml` plus one transformation library writing to a DuckDB offline table and a SQLite online table.
3. No store; compute features inline in the planner.

## Decision
Option 2. Feature definitions live in `features/registry.yaml` with name, version, entity, source,
formula, owner, freshness and safeguards. One function per feature group computes values for an
`(entity, as_of)`; the materialiser writes the same rows to both stores, then the skew check
compares them.

## Consequences
- Fewer moving parts than Feast, and every safeguard is visible in our own code.
- The report maps each concept to Feast terms (feature view, entity, offline and online store,
  point-in-time join) to show the production path.
- Option 3 would fail the "unified feature store" rubric line.
