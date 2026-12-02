# 05.1 Versioning, Orchestration and Observability

Maps to **brief Task 6**. Rubric: "Versioning, Orchestration and Demo" (15%).

## 1. What is versioned, and how

| Artefact | Version identifier | Where | Rollback |
|---|---|---|---|
| Code | Git commit SHA, release tag | Git | Checkout tag |
| Data contracts | `Contract@n` | `contracts/` (git) | Git; old contracts kept for reading old Bronze |
| Raw datasets | SHA-256 per file and per Bronze record | Bronze envelope, manifest | Bronze is immutable; re-run with an earlier `as_of` |
| Catalogue and rubric templates | `catalogue_version`, `rubric_templates_version` | `data/synthetic/reference/` (git), registry | Pin version in config |
| JDs | `jd_id@version` with `effective_from`, `superseded_by` | JD registry | Registry history |
| Gate rules | `gates-x.y` | `config/gates.yaml` | Git |
| Feature definitions | `feature@n`, feature set `fs-x.y` | `features/registry.yaml` | Git; offline rows keep their version |
| Scoring and track policies | `planner-x.y` | `config/track_policies.yaml` | Git |
| Prompts (if LLM used) | `prompt_name@n`, model id | `config/prompts/`, cache keyed by both | Git plus cache |
| Embedding model | Model name and revision | Manifest | Config |
| Plans | `plan_id` + `version` (immutable rows), `plan_hash` | OLTP `plan_version` | `rollback` command creates a new version |
| Runs | `run_id = sha256(input hashes, all versions, as_of)[:16]` | `runtime/<run_id>/manifest.json` | Re-run gives the same ID |

### 1.1 Run manifest (example)

```json
{
  "run_id": "run-3f73a5db3b855a86",
  "mode": "batch",
  "as_of": "2026-11-30",
  "git_sha": "abc1234",
  "versions": {"contracts": "1", "gates": "gates-1.0", "features": "fs-1.0",
               "planner": "planner-1.0", "catalogue": "cat-3", "rubrics": "rub-2",
               "prompts": {"claim_extract": "2"}, "embedding": "all-MiniLM-L6-v2@<rev>"},
  "inputs": [{"source_ref": "case_1_onboarding/resume.txt", "sha256": "…"}],
  "stages": [{"name": "ingestion", "status": "OK", "duration_ms": 412, "records": 23}],
  "outputs": {"plans": [{"case": "p_9a1c…", "version": 1, "plan_hash": "…"}],
              "quarantined": [{"case": "p_77e0…", "codes": ["G2_MISSING_JD_VERSION", "G6_PII_FREE_TEXT"]}]},
  "metrics": {"gate_pass_rate": 0.75, "skew_mismatches": 0}
}
```

## 2. Orchestration

### 2.1 DAG

```mermaid
flowchart LR
  A[ingest] --> B[quality_gates] --> C[conform_silver]
  C --> D[extract_claims] --> E[index_vectors]
  C --> F[load_olap]
  D & F --> G[materialise_features] --> H[skew_check]
  H --> I[generate_plans] --> J[build_rubrics] --> K[schedule]
  K --> L[write_oltp] --> M[reports]
  L --> N[monitoring]
  EV[(event log)] --> X[listen_events] --> Y[replan] --> L
```

| Mode | Entry | Stages |
|---|---|---|
| Batch | `just run batch --as-of 2026-11-30` | A to N for all cases in the input folder |
| On-demand | `just run case --case case_1 --as-of …` | A to N for one case |
| Event-driven | `just run listen --events events/schedule_events.jsonl [--watch]` | X, Y, L, M, N |

### 2.2 Stage contract and failure handling

- Each stage: `run(ctx, inputs) -> StageResult(status, outputs, metrics, errors)`.
- Retry policy per stage (only ingestion and LLM calls retry, 3 attempts, backoff 0.2 s × 2^n).
- Per-case isolation: a case that fails a stage is marked `FAILED_<stage>` and skipped downstream; other cases continue.
- Run status: `SUCCESS`, `PARTIAL` (some cases failed or quarantined), `FAILED` (a global stage failed).
- A failed skew check fails that case's generation, never silently continues.

### 2.3 Logs

Structured JSON lines in `runtime/<run_id>/logs/pipeline.jsonl`:

```json
{"ts":"2026-12-04T09:00:01Z","run_id":"run-3f73…","stage":"quality_gates","case":"p_77e0…","event":"GATE_RESULT","gate":"G6","code":"G6_PII_FREE_TEXT","severity":"BLOCK"}
```

Plus `audit.jsonl` (data actions) and `lineage.jsonl` (inputs and outputs per stage, OpenLineage-style).

## 3. Monitoring

| Signal | Metric | Computed from | Alert or trigger |
|---|---|---|---|
| Data quality | Gate pass rate, quarantine rate per gate and source | `fact_gate_result` | 20% change vs baseline |
| Data drift | Skill vocabulary novelty (share of claims or JD skills not in taxonomy); feature distribution shift (PSI) for `skill_gap`, `stack_delta` | Silver, `feat_offline` | Novelty above 10%, PSI above 0.2 |
| JD and role drift | New JD versions; required-skill changes per role | JD registry | Any new active version |
| Concept drift | Promotion bar change (target competency levels); rising reviewer edit rate on drafts | Registry, review log | Bar change; edit rate above 30% |
| New stack or PoC | Briefs whose target platform has no catalogue module | Claims, catalogue | Any unmapped target |
| Schedule slippage | Share of plans with at-risk transitions; mean finish shift per event type | `fact_plan_version` | Recurring slippage above 25% over two runs |
| Fairness | Gap-score parity across leave and shift groups | `feat_offline` | Any difference above 0.01 |
| Outcomes (post-plan) | Skill lift by module, evaluation pass rate | Evaluation results (never features) | Module with low lift |

## 4. Continual-learning triggers and actions

| Trigger | Automated action | Human action |
|---|---|---|
| New JD version | Re-validate affected cases (G3 remap), re-materialise features, draft new plan versions | Manager reviews diffs |
| Promotion bar change | Recompute readiness gaps for open promotion cases | L&D partner and panel review |
| New tech stack or unmapped PoC target | Open a catalogue gap item; retrieval fallback suggests nearest modules | L&D partner creates or maps a module |
| Vocabulary drift | Report unknown terms | Steward extends skills taxonomy and aliases; bump taxonomy version |
| Recurring slippage | Report by event type and team | Policy review: default bandwidth, buffers per track |
| High reviewer edit rate | Report most-edited module types | Tune policies or rubric templates; bump `planner` version |
| Low skill lift on a module | Report | L&D partner revises module or rubric |

Every action that changes rules, features or templates bumps a version and so produces a new
`run_id` and a traceable change in outputs.

## 5. Production evolution (for the report)

| Prototype | Production |
|---|---|
| Custom DAG runner | Airflow or Dagster, same stage boundaries |
| JSONL event log | Kafka topic with outbox from HRMS and calendars |
| Local files, DuckDB, SQLite | Lakehouse (Delta or Iceberg), cloud warehouse, PostgreSQL |
| Custom feature store | Feast or a managed feature store |
| JSON logs | OpenTelemetry to a log and metrics stack; Evidently for drift |
