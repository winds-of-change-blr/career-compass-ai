# 01.2 Software Requirements Specification (SRS)

Structure adapted from ISO/IEC/IEEE 29148, trimmed for a prototype. Priorities use MoSCoW:
**M** Must (needed for marks), **S** Should (strengthens marks), **C** Could (stretch).
The "Brief" column points to the task number in the assignment brief (T1 to T6, plus
"Sub" for submission instructions). Full traceability is in [01.3](03-traceability-matrix.md).

## 1. Purpose and context

Career Compass AI ingests employee, role, catalogue, schedule and ad hoc document data, validates
and scrubs it, computes features in one shared library, generates a draft prerequisite-ordered
learning plan with evaluation criteria for one of three tracks, and re-plans when schedule events
arrive. Humans approve everything. See the [CONOPS](01-conops.md) for personas and journeys.

## 2. Definitions

| Term | Meaning |
|---|---|
| Track | One of `ONBOARDING`, `PROMOTION`, `STACK_SHIFT` (temporary assignment, secondment or PoC) |
| Case | One employee in one track, the unit the pipeline plans for |
| Unsaid expectation | A responsibility found in Week-1 notes or ad hoc documents that is not in the formal JD |
| Plan | Ordered list of modules with dates, evaluation criteria and reviewers, always a draft until approved |
| Plan version | An immutable snapshot of a plan. Each schedule event that changes dates creates a new version |
| As-of date | The logical date a run is evaluated at. All feature reads are point-in-time at this date |
| Quarantine | Isolated storage for records that fail a gate, with a reason code; never read by features |

## 3. Functional requirements

### 3.1 Tracks and run modes

| ID | Requirement | Priority | Brief |
|---|---|---|---|
| FR-01 | The system shall support the three tracks and determine the track of a case from its input record, rejecting unknown tracks to quarantine. | M | T1 |
| FR-02 | The system shall run in three modes: **batch** (pre-joining preparation, periodic promotion sweep over many cases), **on-demand** (one case, triggered by a Week-1 check-in, a nomination or a PoC tagging), and **event-driven** (schedule events re-plan affected cases). | M | T1, T6 |

### 3.2 Ingestion

| ID | Requirement | Priority | Brief |
|---|---|---|---|
| FR-03 | Ingest **employee and role profiles**: resumes, JDs with version, competency matrices, interview feedback (positives and areas of improvement), appraisals, 360 or mentor feedback, project delivery history, Week-1 unsaid notes, PoC or assignment briefs. | M | T2 |
| FR-04 | Ingest **learning and rubric catalogues**: modules, hours, prerequisites, skills covered, evaluation templates, versioned. | M | T2 |
| FR-05 | Ingest **schedule and workload signals**: HRMS leave and shift feeds, calendar availability, sprint, release and PoC milestone events. | M | T2 |
| FR-06 | Ingest **ad hoc documents**: meeting transcripts, KT documents, meeting notes, linked to a case. | M | T2 |
| FR-07 | Every ingestion shall retry transient failures with bounded exponential backoff, isolate per-record failures, and write a structured audit event (who, what, source, hash, outcome, timestamp). | M | T2 |
| FR-08 | Every ingested record shall carry provenance: source system, source file, ingest time, content hash, and ingest run ID. | M | T2 |

### 3.3 Storage layers

| ID | Requirement | Priority | Brief |
|---|---|---|---|
| FR-09 | **Bronze** shall store raw inputs immutably, append-only, partitioned by source and ingest date. Access restricted (contains PII). | M | T2 |
| FR-10 | **Silver** shall store cleansed, conformed, PII-masked entities (Employee, Role/JD, Skill, Evidence, Module, ScheduleEvent, Document chunk) validated against data contracts. | M | T2 |
| FR-11 | **OLAP** shall hold analytical tables: offline feature tables, plan history, quality metrics, fairness and drift metrics, keyed by pseudonymous ID. | M | T2 |
| FR-12 | **Vector or document store** shall index JDs, rubrics, PoC guides, module descriptions and ad hoc documents as chunks with metadata and version. | M | T2 |
| FR-13 | **OLTP** shall hold active plans, plan versions, timelines, review status and the online feature view, with transactional updates. | M | T2 |
| FR-14 | Unstructured Week-1 notes, PoC briefs and ad hoc documents shall be parsed into structured **claims** (skill or responsibility, evidence span, confidence), reconciled against the formal JD or current assignment as `CONFIRMS`, `EXTENDS` (unsaid) or `CONFLICTS`, and stored with source provenance down to the evidence span. | M | T2 |

### 3.4 Quality gates and governance

| ID | Requirement | Priority | Brief |
|---|---|---|---|
| FR-15 | **G1 Schema.** Validate each record against its versioned data contract (types, enums, ranges). | M | T3 |
| FR-16 | **G2 Completeness.** Reject records missing mandatory fields for their track (for example JD version for onboarding, target JD for promotion, brief and deadline for stack shift). | M | T3 |
| FR-17 | **G3 Freshness and version.** Flag JD or rubric versions that are superseded in the registry, and records older than the configured age. | M | T3 |
| FR-18 | **G4 Consistency.** Detect sharp contradictions, for example the same skill listed as a strength and as a gap, bandwidth greater than capacity, conflicting appraisal and 360 ratings beyond a threshold. | M | T3 |
| FR-19 | **G5 Schedule feed.** Detect a missing or stale schedule feed and fall back to a documented default bandwidth, flagging the plan as `ASSUMED_CAPACITY`. | M | T3 |
| FR-20 | **G6 PII.** Detect PII and sensitive data in structured and free text (names, emails, phones, Aadhaar, PAN, health details). Mask or pseudonymise in Silver; quarantine where free text cannot be safely scrubbed. | M | T3 |
| FR-21 | **G7 Leakage fields.** Detect outcome fields (post-training scores, promotion or PoC outcomes, probation results) in inputs and strip them from the feature path, logging the event. | M | T3, T4 |
| FR-22 | Each failed record goes to **Quarantine** with gate ID, reason code, severity and remediation hint. Severity decides routing: `BLOCK` (quarantine), `FALLBACK` (proceed with a documented default and a flag), `WARN` (proceed, log). | M | T3 |
| FR-23 | **RBAC** shall restrict field visibility by role: interview notes, promotion committee inputs, appraisal text and calendar details are visible only to the roles in the access matrix in [03.1](../03-data-and-ai/01-data-quality-and-governance.md). | M | T3 |
| FR-24 | The system shall record purpose, consent reference and retention class for personal data, and support erasure of a data principal's records across layers (DPDP). | S | T3 |

### 3.5 Features

| ID | Requirement | Priority | Brief |
|---|---|---|---|
| FR-25 | Compute **fitment and gap** features: JD skill match, interview or appraisal strength, improvement severity, Week-1 unsaid responsibility delta, promotion readiness gap, stack delta, ramp-up urgency. | M | T4 |
| FR-26 | Compute **schedule and capacity** features: weekly available learning hours, upcoming high-load windows, module prerequisite depth. | M | T4 |
| FR-27 | Provide a **feature store** with a registry (name, version, owner, source, formula, entity, freshness, safeguards), an offline view (point-in-time, for analysis and backtests) and an online view (latest, for plan generation), both populated by the same transformation code. | M | T4 |

### 3.6 Plan, rubric and schedule engine

| ID | Requirement | Priority | Brief |
|---|---|---|---|
| FR-28 | Generate an ordered, **prerequisite-aware** plan per case, with track-specific policy (urgency, depth, evaluation style). | M | T5 |
| FR-29 | Attach **evaluation criteria** to each module: hands-on task or PoC demo deliverable, rubric with criteria and weights, pass threshold, designated reviewer role. | M | T5 |
| FR-30 | Every plan item shall carry a **rationale** that names the gap, the source evidence and the feature values that selected it. | M | T5 |
| FR-31 | Consume **schedule events** (release crunch, quarter-end close, shift duty, travel, PoC deadline shift, leave, bandwidth change) and recalculate module dates and evaluation checkpoints without breaking prerequisite order. | M | T5 |
| FR-32 | Each recalculation shall create a new immutable plan version and a **timeline diff** (per module old and new dates, shift in days, at-risk flag change, triggering event). | M | T5 |
| FR-33 | Event handling shall be **idempotent** (same event ID applied twice has no effect) and support rollback to any previous plan version. | S | T5, T6 |
| FR-34 | Flag a plan **at risk** when the projected finish passes a hard deadline, and propose options (reduce scope to must-have modules, request bandwidth) for the manager, never applying them automatically. | S | T5 |
| FR-35 | Produce sample outputs for all three cases **before and after** a disruption. | M | T5 |

### 3.7 Versioning, orchestration and monitoring

| ID | Requirement | Priority | Brief |
|---|---|---|---|
| FR-36 | Version datasets (content hash), feature definitions, gate rules, scoring rules, prompts and plans. Each run writes a **manifest** of every version and hash used. | M | T6 |
| FR-37 | Orchestrate Ingestion → Quality Gates → Feature Store → Plan and Evaluation Generation → Schedule Event Listener as a DAG with stage-level logs, retries, and failure isolation. | M | T6 |
| FR-38 | Compute monitoring metrics per run (quarantine rate, feature distributions, plan length, slippage) and raise **drift and continual-learning triggers** for evolving JDs, changing promotion bars, new tech stacks or PoCs, and recurring schedule slippage. | M | T6 |
| FR-39 | Provide a CLI to run each mode and each stage, and to show a case's plan history and diff. | S | T6 |
| FR-40 | Provide a minimal read-only viewer (HTML report) for plans and diffs for the demo. | C | Sub |

## 4. AI-specific requirements

| ID | Requirement | Priority | Brief |
|---|---|---|---|
| AIR-01 | **No training-serving skew.** Offline and online feature values come from one transformation function. A skew check compares them for every case on every run and fails the run on mismatch. | M | T4 |
| AIR-02 | **No leakage.** Feature computation reads only data with `event_time <= as_of`, never reads outcome fields, and backtests use point-in-time joins. | M | T4 |
| AIR-03 | **Fairness.** Capacity inputs (leave, shifts, crunch) may change timing only. They never change fitment, gap, readiness scores, module selection or rubric thresholds. Verified by an invariance test. | M | T4 |
| AIR-04 | **Human oversight.** Every plan, rubric and recommendation is created as `DRAFT_PENDING_REVIEW`. No path auto-approves a promotion, fails probation or changes employment status. | M | T1 |
| AIR-05 | **Grounding and fallback.** Any LLM or embedding call must return schema-validated output, have a versioned prompt, cache its response for reproducibility, and have a deterministic fallback so the pipeline runs offline. | M | T5, T6 |
| AIR-06 | **Explainability.** A reviewer can see why each module was chosen (see FR-30) and why a record was quarantined (see FR-22). | M | T3, T5 |

## 5. Non-functional requirements

| ID | Category | Requirement | Target | Priority |
|---|---|---|---|---|
| NFR-01 | Reproducibility | Same inputs, versions and as-of date produce byte-identical plans and the same run ID | 100% of reruns | M |
| NFR-02 | Latency | Event-driven re-plan for one case, from event ingest to new plan version | p95 under 2 s on a laptop | M |
| NFR-03 | Auditability | Every plan item, quarantine decision and feature value traces to input hashes and versions | 100% of records | M |
| NFR-04 | Privacy | No unmasked PII outside Bronze and Quarantine; PII scan of Silver, OLAP and outputs finds nothing | 0 findings | M |
| NFR-05 | Reliability | A bad record or failing stage for one case does not stop other cases | Verified by test | M |
| NFR-06 | Portability | Runs offline on macOS or Linux with Python 3.12 via `just setup` and one run command | Fresh clone to first run under 10 min | M |
| NFR-07 | Maintainability | Ruff, mypy and pytest pass in `just check`; core modules have unit tests | Line coverage of core at least 80% | S |
| NFR-08 | Size | Submission bundle size | 8 MB or less | M |
| NFR-09 | Security | Secrets only in `.env`, never committed; RBAC enforced on report rendering | Verified by review | M |
| NFR-10 | Scalability (design) | Design describes how each local component maps to a scalable production service | Documented in architecture | S |

## 6. Success metrics

These are defined in detail in [CONOPS section 8](01-conops.md#8-success-metrics). The prototype
measures the ones marked **P** on the synthetic data; the rest are designed and described.

| Metric | Type | Definition | Target | Measured in prototype |
|---|---|---|---|---|
| Plan relevance | Business / AI | Share of plan modules that map to a gold-labelled gap for the case | at least 0.8 | P |
| Gap recall | AI | Share of gold-labelled gaps covered by the plan | at least 0.9 | P |
| Rubric clarity | Business | Every module has task, criteria, threshold, reviewer; SME clarity rating in pilot | 100% complete; rating at least 4 of 5 | P (completeness) |
| Schedule-update latency | NFR | See NFR-02 | p95 under 2 s | P |
| Prerequisite validity | AI | Plans with zero prerequisite violations, before and after events | 100% | P |
| Quarantine precision and recall | Data | Malformed records caught and clean records passed on the labelled set | 100% on the four cases | P |
| Fairness parity | Responsible AI | Gap and fitment scores identical with and without leave or shift events; content parity of plans | Zero difference | P |
| Skill lift after training | Business | Post-assessment minus pre-assessment score per module, measured after the plan, never used as a feature | Pilot target +20 points | Designed only |
| Time to productivity | Business | Days from joining to first independent delivery, onboarding track | Reduce by 20% in pilot | Designed only |
| Auditability | NFR | See NFR-03 | 100% | P |

## 7. Constraints and must-not-do

See [CONOPS section 6](01-conops.md#6-must-not-do-boundaries). These are binding requirements,
tested in the [test strategy](../04-quality/01-test-and-evaluation-strategy.md).
