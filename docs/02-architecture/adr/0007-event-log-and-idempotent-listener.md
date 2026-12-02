# ADR-0007: Append-only event log with an idempotent listener

- Status: Proposed
- Date: 2026-11-30
- Deciders: Niraj, Krishna, Pritesh, Viganesh, Vishal
- Requirements: FR-31 to FR-33, NFR-02

## Context
Schedule changes must re-plan affected cases quickly, exactly once, and be replayable for audit.

## Options considered
1. In-process event bus reading an append-only event log (JSONL), with an `event_applied` table in OLTP for idempotency.
2. Redis Streams or Kafka in Docker.
3. File watcher on a drop folder.

## Decision
Option 1, with a `listen` CLI that consumes new events (and a `--watch` flag that tails a drop
folder for the live demo). Each event is validated against the `ScheduleEvent` contract, checked
against `event_applied` by `event_id`, applied in `received_on` order, and recorded with the
resulting plan version.

## Consequences
- Replaying the log from scratch reproduces the same plan versions (NFR-01).
- Production mapping: Kafka topic `schedule-events` keyed by employee, consumer group, outbox
  pattern from HRMS, documented in the report.
