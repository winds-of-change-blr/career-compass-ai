# 02.3 Architecture Decision Records

We record each significant decision as a short ADR in the [MADR](https://adr.github.io/madr/)
style: context, options, decision, consequences. ADRs feed the "tool choice justification" the
brief asks for, and section 7 of the report is built from this index.

**Lifecycle.** `Proposed` → `Accepted` (the team agrees at the M1 design review) →
optionally `Superseded by ADR-xxxx`. ADRs are never edited after acceptance except to change status.

| ADR | Title | Status |
|---|---|---|
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](0002-python-uv-pydantic-contracts.md) | Python 3.12, uv and pydantic data contracts | Proposed |
| [0003](0003-storage-layers-embedded-engines.md) | Storage layers on embedded engines (Parquet, DuckDB, SQLite) | Proposed |
| [0004](0004-vector-store-and-embeddings.md) | Vector store and embeddings with a deterministic fallback | Proposed |
| [0005](0005-lightweight-feature-store.md) | Lightweight in-repo feature store instead of Feast | Proposed |
| [0006](0006-orchestration-custom-dag-runner.md) | Custom DAG runner for orchestration | Proposed |
| [0007](0007-event-log-and-idempotent-listener.md) | Append-only event log with an idempotent listener | Proposed |
| [0008](0008-versioning-and-lineage.md) | Versioning by git plus content hashes and a run manifest | Proposed |
| [0009](0009-hybrid-generation-llm-for-extraction-only.md) | Rules and retrieval for planning; LLM only for extraction | Proposed |
| [0010](0010-pii-detection-and-masking.md) | PII detection and masking approach | Proposed |

To add one: copy the template below to `NNNN-short-title.md`, set status `Proposed`, open a PR.

```markdown
# ADR-NNNN: Title
- Status: Proposed
- Date: YYYY-MM-DD
- Deciders: Niraj, Krishna, Pritesh, Viganesh, Vishal
- Requirements: FR-xx, NFR-xx

## Context
## Options considered
## Decision
## Consequences
```
