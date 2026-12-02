# 02.1 Solution Architecture

Views follow the C4 model (context, container, component) plus runtime sequence views, in the
spirit of ISO/IEC/IEEE 42010 (architecture described by viewpoints that answer stakeholder
concerns). Decisions referenced as ADR-xxxx are in [adr/](adr/README.md).

## 1. Architectural drivers

| Driver | Source | Architectural response |
|---|---|---|
| Three tracks, one pipeline | T1, FR-01 | Track is data, not code: one pipeline with track policies in config |
| Three run modes | FR-02 | Same stage functions invoked by a batch runner, a CLI on-demand entry and an event listener |
| Auditability and reproducibility | NFR-01, NFR-03 | Immutable Bronze, content hashes, versioned rules, run manifest, lineage events |
| No skew, no leakage | AIR-01, AIR-02 | One transformation library for offline and online; point-in-time reads with `as_of` |
| Fairness | AIR-03 | Capacity features are a separate feature group that only the scheduler may read |
| Privacy (DPDP) | FR-20, FR-23 | PII stops at Bronze and Quarantine; Silver and above are masked and pseudonymised; RBAC on outputs |
| Human in the loop | AIR-04 | All generated artefacts are drafts with a review state machine |
| Offline, laptop demo, 8 MB | NFR-06, NFR-08 | Embedded engines (DuckDB, SQLite, local vector index); deterministic fallbacks |

## 2. Level 1: System context

```mermaid
flowchart TB
  emp([Employee])
  mgr([Manager: hiring, reporting or PoC])
  ld([L&D partner])
  sme([SME assessor])
  steward([Data steward])
  subgraph sys[Career Compass AI]
    core[Pipeline, feature store, plan and schedule engine]
  end
  hrms[(HRMS: profiles, leave, shifts)]
  ats[(ATS: resumes, interviews)]
  perf[(Performance: appraisals, 360)]
  lms[(LMS: modules, rubric templates)]
  cal[(Calendars, sprint and PoC trackers)]
  docs[(Ad hoc docs: transcripts, KT, notes)]
  llm[[Optional LLM API]]
  hrms & ats & perf & lms & docs -->|batch or on-demand files| core
  cal -->|schedule events| core
  core -.->|claim extraction, optional| llm
  core -->|draft plan, rubric, diff| mgr
  core -->|own plan| emp
  mgr -->|approve, raise events| core
  emp -->|raise leave or travel| core
  ld -->|catalogue, metrics| core
  sme -->|score evaluation| core
  steward -->|quarantine review, erasure| core
```

In the prototype every external system is a folder of synthetic files; the LLM is optional.

## 3. Level 2: Containers

```mermaid
flowchart LR
  subgraph ingest[Ingestion service]
    conn[Source connectors<br/>retry, backoff, isolation]
    claims[Claim extractor and reconciler]
  end
  subgraph quality[Quality and governance]
    gates[Gates G1 to G7]
    router[Severity router]
    pii[PII masker and pseudonymiser]
  end
  subgraph storage[Storage layers]
    bronze[(Bronze<br/>raw, immutable)]
    quar[(Quarantine)]
    silver[(Silver<br/>Parquet, contracts)]
    olap[(OLAP<br/>DuckDB)]
    vec[(Vector and document store)]
    oltp[(OLTP<br/>SQLite)]
  end
  subgraph fs[Feature store]
    reg[Registry YAML]
    tx[Shared transforms]
    off[(Offline view in OLAP)]
    on[(Online view in OLTP)]
  end
  subgraph gen[Generation]
    sel[Module selector]
    plan[Planner]
    rub[Rubric builder]
  end
  subgraph sched[Schedule engine]
    bus[Event log and listener]
    eng[Scheduler and differ]
  end
  orch[Orchestrator<br/>DAG, manifest, logs]
  mon[Monitoring and drift]
  cli[CLI and reports, RBAC filtered]

  conn --> bronze --> gates --> router
  router -->|BLOCK| quar
  router -->|PASS, FALLBACK, WARN| pii --> silver
  silver --> claims --> silver
  silver --> olap
  silver --> vec
  silver --> tx --> off & on
  reg -.-> tx
  on --> sel --> plan --> rub --> oltp
  vec --> sel
  bus --> eng --> oltp
  on --> eng
  orch -.controls.-> ingest & quality & fs & gen & sched
  olap --> mon
  oltp --> cli
```

| Container | Responsibility | Tech (prototype) | Production mapping |
|---|---|---|---|
| Ingestion service | Read sources, retry, provenance, write Bronze | Python, pydantic | Managed connectors (Airbyte, Fivetran), cloud functions |
| Claim extractor | Turn unstructured text into structured claims with evidence spans; reconcile to JD | Rules plus optional LLM with JSON schema (ADR-0009) | LLM service behind a gateway with prompt registry |
| Quality and governance | Gates, routing, PII masking, RBAC, DPDP metadata | Python, pydantic, regex plus checksum detectors (ADR-0010) | Great Expectations or Soda, Presidio, data catalog policies |
| Bronze / Silver | Raw and conformed data | JSON files / Parquet on local disk (ADR-0003) | Object storage with Delta or Iceberg |
| OLAP | Analytics, offline features, metrics | DuckDB | Snowflake, BigQuery, Databricks SQL |
| Vector and document store | JDs, rubrics, PoC guides, modules, ad hoc docs | LanceDB with local embeddings, TF-IDF fallback (ADR-0004) | pgvector, OpenSearch, Pinecone |
| OLTP | Active plans, versions, review state, online features | SQLite (ADR-0003) | PostgreSQL |
| Feature store | Registry, shared transforms, offline and online views | Custom, small (ADR-0005) | Feast, Tecton, Databricks Feature Store |
| Generation | Select, order and evaluate modules | Python rules, scoring, retrieval | Same, as a service |
| Schedule engine | Event log, listener, scheduler, differ | In-process event bus with append-only log (ADR-0007) | Kafka or Pub/Sub plus a consumer service |
| Orchestrator | DAG, retries, manifest, stage logs | Custom runner (ADR-0006) | Airflow, Dagster or Prefect |
| Monitoring | Metrics, drift, triggers | Python plus DuckDB | Evidently, Grafana |

## 4. Level 3: Components (code layout)

```
src/career_compass/
  cli.py                     # Typer: run batch | run case | listen | show | erase
  config/                    # settings, versions, track policies, gate rules (YAML)
  contracts/                 # pydantic models = data contracts (versioned)
  ingestion/                 # connectors, retry, provenance, claims/
  quality/                   # gates g1..g7, router, pii
  governance/                # rbac, dpdp
  storage/                   # bronze, silver, olap, vector, oltp adapters behind interfaces
  features/                  # registry.yaml, transforms/, capacity, store, safeguards
  generation/                # select, plan, rubric, explain
  scheduling/                # engine, events, diff, risk
  orchestration/             # dag, stages, manifest, lineage
  monitoring/                # metrics, drift, triggers
  reporting/                 # markdown and html renderers with RBAC filters
data/synthetic/              # case_1..case_4, reference/
runtime/                     # generated per run (git-ignored), mirrors the storage layers
```

Each stage exposes `run(ctx: RunContext, inputs) -> StageResult`. `RunContext` carries `run_id`,
`as_of`, versions and loggers, which is how reproducibility and lineage are enforced everywhere.
Storage is accessed only through adapter interfaces so local engines can be swapped for cloud ones.

## 5. Runtime views

### 5.1 Batch or on-demand plan generation

```mermaid
sequenceDiagram
  autonumber
  participant O as Orchestrator
  participant I as Ingestion
  participant Q as Quality gates
  participant S as Silver / OLAP / Vector
  participant F as Feature store
  participant G as Generator
  participant T as OLTP
  O->>I: ingest(sources, run_id, as_of)
  I->>I: retry, hash, provenance
  I-->>S: write Bronze
  O->>Q: validate(bronze batch)
  Q-->>S: PASS / FALLBACK / WARN to Silver (masked)
  Q-->>S: BLOCK to Quarantine with reason
  O->>I: extract claims (Week-1, PoC brief, ad hoc)
  I-->>S: claims with evidence spans
  O->>F: materialise(as_of)
  F->>F: same transforms to offline and online, skew check
  O->>G: generate(case)
  G->>F: get_online_features(case)
  G->>S: retrieve modules and rubric templates
  G-->>T: plan v1 DRAFT_PENDING_REVIEW, rubric, rationale
  O-->>O: write manifest, stage logs, lineage
```

### 5.2 Event-driven re-plan

```mermaid
sequenceDiagram
  autonumber
  participant E as Event source
  participant L as Listener
  participant Q as Event gate
  participant F as Feature store
  participant SE as Scheduler
  participant T as OLTP
  E->>L: ScheduleEvent(event_id, case, type, window, hours)
  L->>Q: validate contract, idempotency key
  alt already applied
    Q-->>L: no-op, logged
  else new
    L->>F: refresh capacity features only
    L->>SE: replan(active plan, capacity)
    SE->>SE: keep order and content, shift dates, checkpoints
    SE-->>T: plan v(n+1) and timeline diff, at-risk flag
    SE-->>L: notify manager (draft)
  end
```

Note that the re-plan path reads only capacity features. Fitment and gap features and module
selection are unchanged by schedule events, which is the fairness guarantee in AIR-03.

## 6. Cross-cutting concerns

| Concern | Approach |
|---|---|
| Security and access | RBAC matrix applied when rendering any output; Bronze and Quarantine restricted to data steward |
| Error handling | Per-record isolation; typed errors; retry only transient I/O; stage failure marks the stage, not the run, as failed for that case |
| Observability | Structured JSON logs per stage with `run_id`, `case_id` (pseudonym), `stage`, `duration_ms`, `outcome` |
| Configuration | `config/*.yaml` versioned in git; every version string recorded in the manifest |
| Time | Injected `as_of` clock; no `datetime.now()` in business logic |

## 7. Key trade-offs

| Decision | Chosen | Alternative | Why |
|---|---|---|---|
| Generation approach | Rules, scoring and retrieval; LLM only for extraction | LLM generates the plan | Deterministic, explainable, testable, offline; plan logic is a constraint problem, not a language problem |
| Orchestration | Custom DAG runner | Airflow or Dagster | Zero infrastructure for a reliable demo; stage contracts map one to one onto Airflow tasks later |
| Feature store | Custom registry and two views | Feast | Feast adds setup without adding marks; the concepts (registry, offline and online, point-in-time) are shown directly |
| Storage | Embedded engines | Cloud warehouse | Offline, free, small; adapter interfaces keep the production path open |
