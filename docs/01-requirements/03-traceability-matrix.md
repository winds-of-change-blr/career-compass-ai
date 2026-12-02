# 01.3 Requirements Traceability Matrix (RTM)

This is the control document that keeps us honest against the marking rubric. Every row starts
from a line of the brief, so a reviewer can check coverage top-down. Update this file in the same
PR as any change to requirements, design, tests or deliverables.

Columns: **Brief item** → **Requirement IDs** ([SRS](02-srs.md)) → **Design section** → **Work
package** ([WBS](../00-project/02-wbs-and-milestones.md)) → **Tests** ([test strategy](../04-quality/01-test-and-evaluation-strategy.md))
→ **Evidence in submission** → **Rubric line (weight)**.

## 1. Brief to requirements to evidence

| # | Brief item | Requirements | Design | WP | Tests | Evidence in submission | Rubric (weight) |
|---|---|---|---|---|---|---|---|
| T1.1 | CONOPS across three journeys, personas | FR-01 | [CONOPS §3, §4](01-conops.md) | WP-1 | TC-70 | Report §1, demo intro | CONOPS (15%) |
| T1.2 | Human-AI posture, never auto-approve | AIR-04 | [CONOPS §5, §6](01-conops.md) | WP-1, WP-7 | TC-50, TC-51 | Report §1, plan status in outputs | CONOPS (15%) |
| T1.3 | Operational constraints, must-not-do | MND-01 to 08 | [CONOPS §6, §9](01-conops.md) | WP-1 | TC-50 to TC-55 | Report §1 | CONOPS (15%) |
| T1.4 | Map structured and unstructured sources | FR-03 to FR-06 | [Data arch §2](../02-architecture/02-data-architecture.md) | WP-2 | n/a | Report §2 source map | CONOPS (15%) |
| T1.5 | Business, ML/AI and NFR metrics | SRS §6, NFR-01 to 10 | [CONOPS §8](01-conops.md) | WP-1, WP-10 | TC-72 | Report §1 metrics, metrics output | CONOPS (15%) |
| T1.6 | System boundary, stakeholder flows, run modes | FR-02 | [CONOPS §2, §7](01-conops.md), [Solution arch §3](../02-architecture/01-solution-architecture.md) | WP-1, WP-2 | TC-60 | Report §1 diagrams | CONOPS (15%) |
| T2.1 | Ingest profiles, catalogues, schedules, ad hoc docs | FR-03 to FR-06 | [Data arch §3](../02-architecture/02-data-architecture.md) | WP-4 | TC-01 to TC-04 | `stages/01_ingestion`, logs | Pipeline (30%) |
| T2.2 | Bronze, Silver, OLAP, Vector, OLTP layout | FR-09 to FR-13 | [Data arch §4](../02-architecture/02-data-architecture.md), ADR-0003, ADR-0004 | WP-4 | TC-05, TC-06 | Storage diagram, storage folders | Pipeline (30%) |
| T2.3 | Parse and reconcile unsaid notes, PoC briefs, ad hoc docs with provenance | FR-14, AIR-05 | [Data arch §5](../02-architecture/02-data-architecture.md), ADR-0009 | WP-4 | TC-07, TC-08 | Claims table with evidence spans | Pipeline (30%) |
| T2.4 | Error handling, retries, structured audit logs | FR-07, FR-08 | [Data arch §3.3](../02-architecture/02-data-architecture.md) | WP-4 | TC-09 | `audit.jsonl` | Pipeline (30%) |
| T3.1 | Schema, mandatory, stale version, conflicts, missing feeds, PII | FR-15 to FR-21 | [DQ §2](../03-data-and-ai/01-data-quality-and-governance.md) | WP-5 | TC-10 to TC-17 | Gate report | Pipeline (30%) |
| T3.2 | Quarantine and fallback routing | FR-22 | [DQ §3](../03-data-and-ai/01-data-quality-and-governance.md) | WP-5 | TC-18, TC-19 | Quarantine folder, Case 4 demo | Pipeline (30%) |
| T3.3 | Privacy, RBAC, DPDP | FR-23, FR-24, NFR-04 | [DQ §4, §5](../03-data-and-ai/01-data-quality-and-governance.md), ADR-0010 | WP-5 | TC-52 to TC-55 | Report §3 DPDP controls, RBAC views | Pipeline (30%) |
| T4.1 | Fitment and gap features | FR-25 | [Features §3](../03-data-and-ai/02-feature-specification.md) | WP-6 | TC-20, TC-21 | Feature tables | Feature store (20%) |
| T4.2 | Schedule and capacity features | FR-26 | [Features §3](../03-data-and-ai/02-feature-specification.md) | WP-6 | TC-22 | Feature tables | Feature store (20%) |
| T4.3 | Prevent skew, leakage, fairness bias | AIR-01 to AIR-03 | [Features §5](../03-data-and-ai/02-feature-specification.md) | WP-6 | TC-23 to TC-27 | Skew report, tests, report §4 | Feature store (20%) |
| T4.4 | Feature store with offline and online retrieval | FR-27 | [Features §4](../03-data-and-ai/02-feature-specification.md), ADR-0005 | WP-6 | TC-23, TC-28 | Registry YAML, offline and online stores | Feature store (20%) |
| T4.5 | Feature metadata documentation | FR-27 | [Features §3](../03-data-and-ai/02-feature-specification.md) | WP-6, WP-11 | n/a | Report §4 feature table | Feature store (20%) |
| T5.1 | Prerequisite-aware plan per track | FR-28, FR-30 | [Engine §2](../03-data-and-ai/03-plan-and-schedule-engine.md) | WP-7 | TC-30 to TC-33 | Plans for Cases 1 to 3 | Plan engine (20%) |
| T5.2 | Evaluation criteria per module | FR-29 | [Engine §3](../03-data-and-ai/03-plan-and-schedule-engine.md) | WP-7 | TC-34, TC-35 | Rubrics in plan output | Plan engine (20%) |
| T5.3 | Event-driven recalculation, versioned diff | FR-31 to FR-34 | [Engine §4](../03-data-and-ai/03-plan-and-schedule-engine.md), ADR-0007 | WP-8 | TC-40 to TC-46 | Diffs, live demo | Plan engine (20%) |
| T5.4 | Before and after outputs for three cases | FR-35 | [Engine §5](../03-data-and-ai/03-plan-and-schedule-engine.md) | WP-8 | TC-47 | `before_after.md` | Plan engine (20%) |
| T6.1 | Version data, features, rules, prompts, plans | FR-36, NFR-01 | [Ops §2](../05-operations/01-versioning-orchestration-observability.md), ADR-0008 | WP-9 | TC-60 to TC-62 | Run manifest | Versioning (15%) |
| T6.2 | Orchestrate end-to-end with stage logs and failure handling | FR-37, NFR-05 | [Ops §3](../05-operations/01-versioning-orchestration-observability.md), ADR-0006 | WP-9 | TC-63, TC-64 | Execution logs | Versioning (15%) |
| T6.3 | Monitoring, drift and continual-learning triggers | FR-38 | [Ops §4, §5](../05-operations/01-versioning-orchestration-observability.md) | WP-9 | TC-65, TC-66 | Drift report | Versioning (15%) |
| Sub-1 | Synthetic data, four cases incl. malformed | FR-35 | [Synthetic data spec](../03-data-and-ai/04-synthetic-data-spec.md) | WP-3 | TC-70 | `data/synthetic/` | Pipeline (30%) |
| Sub-2 | Tool choices documented and justified | all ADRs | [ADR index](../02-architecture/adr/README.md) | WP-2 | n/a | Report §7 tool justification | Versioning (15%) |
| Sub-3 | Report PDF | all | [Submission plan §2](../06-delivery/01-submission-plan.md) | WP-11 | Review checklist | PDF | All |
| Sub-4 | Demo video 5 min or less | FR-22, FR-28, FR-31 | [Submission plan §3](../06-delivery/01-submission-plan.md) | WP-12 | TC-73 dry run | Video | Versioning and demo (15%) |
| Sub-5 | Bundle 8 MB or less or Drive link | NFR-08 | [Submission plan §4](../06-delivery/01-submission-plan.md) | WP-12 | TC-74 | Bundle | All |
| X-1 | Run modes usable from a CLI | FR-39 | [Ops §2.1](../05-operations/01-versioning-orchestration-observability.md) | WP-9 | TC-60 | README run commands | Versioning (15%) |
| X-2 | Schedule-update latency metric | NFR-02 | [CONOPS §8](01-conops.md) | WP-8, WP-10 | TC-71 | Eval report | Plan engine (20%) |
| X-3 | Auditability of every decision | NFR-03 | [Data arch §6](../02-architecture/02-data-architecture.md) | WP-4, WP-9 | TC-61, TC-62 | Lineage and audit logs | Versioning (15%) |
| X-4 | Runs offline with one command; maintainable code | NFR-06, NFR-07 | ADR-0002, ADR-0003 | WP-2, WP-10 | `just check`, TC-70 | README | Versioning (15%) |
| X-5 | Security of secrets and outputs | NFR-09 | [DQ §4](../03-data-and-ai/01-data-quality-and-governance.md) | WP-5 | TC-52, TC-55 | Report §4 | Pipeline (30%) |
| X-6 | Production scalability path described | NFR-10 | [Solution arch §3](../02-architecture/01-solution-architecture.md), [Ops §5](../05-operations/01-versioning-orchestration-observability.md) | WP-2, WP-11 | n/a | Report §2, §7 | Versioning (15%) |

## 2. Rubric coverage summary

| Rubric line | Weight | Requirements | Lead owner | Demo moment |
|---|---|---|---|---|
| Problem formulation and CONOPS | 15% | FR-01, FR-02, AIR-04, MND-* , metrics | Viganesh (CONOPS), Niraj (metrics) | 0:00 to 0:40 |
| Data pipeline and quality gates | 30% | FR-03 to FR-24, NFR-04 | Pritesh (ingestion, storage), Viganesh (gates, DPDP) | 0:40 to 2:00 |
| Feature store and skew or leakage prevention | 20% | FR-25 to FR-27, AIR-01 to AIR-03 | Krishna | 2:00 to 2:50 |
| Plan, evaluation and schedule engine | 20% | FR-28 to FR-35, AIR-06 | Krishna (plan, rubric), Vishal (schedule) | 2:50 to 4:15 |
| Versioning, orchestration and demo | 15% | FR-36 to FR-40, NFR-01 | Niraj (orchestration), Vishal (demo) | 4:15 to 5:00 |

## 3. Gap check against the existing spike (branch `Krishna`)

The prototype on branch `Krishna` (commit `b25e087`) is treated as a spike. Status per requirement
group, to be confirmed at the M1 design review:

| Area | Spike status | Gap to close |
|---|---|---|
| Three tracks, four cases | Present (plus a fifth masked-fallback case) | Align case fields with the [synthetic data spec](../03-data-and-ai/04-synthetic-data-spec.md) (appraisals, 360, delivery history for Case 2; PoC brief for Case 3) |
| Ad hoc documents (FR-06) | Not present | Add transcripts, KT docs, meeting notes ingestion and claim extraction |
| Storage layers (FR-09 to FR-13) | Bronze, Silver, Quarantine, SQLite OLTP, JSONL OLAP | Real OLAP engine and real vector store per ADR-0003 and ADR-0004 |
| Claims and reconciliation (FR-14) | Unsaid notes stored as text | Claim extraction with `CONFIRMS / EXTENDS / CONFLICTS` and evidence spans |
| Quality gates (FR-15 to FR-22) | Seven gate families | Map to G1 to G7 IDs and severity routing |
| Feature store (FR-27) | Unified path and skew check | Registry with metadata; offline point-in-time table |
| Plan, rubric, scheduler (FR-28 to FR-34) | Present, with diffs and idempotency | Rubric criteria and weights per module; rationale per item |
| Versioning and orchestration (FR-36, FR-37) | Run manifest, custom orchestrator | Prompt and rule versions in manifest; lineage events |
| Repo conventions | Uses `requirements.txt` and `python -m src.main` | Move to `uv` and `just run` per repo setup (RAID I-01) |
