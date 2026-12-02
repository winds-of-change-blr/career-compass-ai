# ADR-0006: Custom DAG runner for orchestration

- Status: Proposed
- Date: 2026-11-30
- Deciders: Niraj, Krishna, Pritesh, Viganesh, Vishal
- Requirements: FR-02, FR-37, NFR-05, NFR-06

## Context
The workflow is Ingestion → Quality Gates → Feature Store → Plan and Evaluation → Schedule
Event Listener, in three run modes, with stage logs, retries and failure handling.

## Options considered
1. Custom in-process DAG runner with typed stage contracts.
2. Prefect 3 (runs locally without a server, has a UI).
3. Dagster (assets model fits data layers well).
4. Airflow (industry standard, heavy locally).

## Decision
Option 1 for the prototype, because the demo must be reliable and one command. The runner
provides: topological stage order, per-stage retry policy, per-case failure isolation, stage
timings and JSON logs, and the run manifest. Stages are plain functions with
`run(ctx, inputs) -> StageResult`, so wrapping them as Prefect flows or Airflow tasks is mechanical.

Stretch (Could): a thin Prefect wrapper for a UI screenshot in the report.

## Consequences
- We document the Airflow or Dagster mapping in the report to show production thinking.
- No scheduler daemon; batch "schedules" are simulated by CLI invocations with an `--as-of` date.
