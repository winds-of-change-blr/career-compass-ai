# ADR-0003: Storage layers on embedded engines

- Status: Proposed
- Date: 2026-11-30
- Deciders: Niraj, Krishna, Pritesh, Viganesh, Vishal
- Requirements: FR-09 to FR-13, NFR-06, NFR-08, NFR-10

## Context
The brief requires distinct Bronze, Silver, OLAP, Vector or document, and OLTP layers. The demo
must run offline on a laptop and the bundle must stay under 8 MB.

## Options considered
1. Embedded: JSON files (Bronze), Parquet (Silver), DuckDB (OLAP), SQLite (OLTP), local vector index.
2. Docker Compose: MinIO, PostgreSQL, ClickHouse, Qdrant.
3. Cloud free tiers: BigQuery, Supabase, Pinecone.
4. Everything in SQLite and JSONL (as in the spike).

## Decision
Option 1. Each layer uses an engine whose behaviour matches its role (columnar analytics in
DuckDB, transactional updates in SQLite, immutable files in Bronze) with zero setup. All access goes
through adapter interfaces so the production mapping (object storage with Delta or Iceberg,
Snowflake or BigQuery, PostgreSQL) is a configuration change, which we describe in the report.

## Consequences
- Option 4 blurs OLAP and OLTP, which the rubric explicitly marks (30%), so we move beyond the spike.
- Option 2 is more realistic but adds a fragile dependency for the demo.
- Databases are generated at runtime and never bundled.
