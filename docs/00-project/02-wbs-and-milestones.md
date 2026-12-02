# 00.2 WBS, Milestones and Task Breakdown

## 1. Delivery approach

We use a **hybrid, design-first iterative** lifecycle, which is the common pattern for AI systems today:

1. **Design baseline (stage-gated).** Requirements, architecture, data contracts and ADRs are
   agreed and tagged before build. This matters here because 45% of the marks are for design
   quality (CONOPS, pipeline design, governance), not code.
2. **Build in vertical slices (iterative).** Each slice runs end to end on one case before we widen it.
   Slice 1 is Case 1 through every stage. Slice 2 adds Cases 2 and 3. Slice 3 adds Case 4 and the
   event-driven flow. This avoids "every stage half done" at the deadline.
3. **Evaluation-driven.** Tests and AI evaluation checks (gap recall, leakage, fairness invariance)
   are written with each slice, not at the end.
4. **Docs as code.** The report is assembled from these Markdown docs, so writing it is continuous.

## 2. Milestones

The submission date comes from the course announcement and is not yet confirmed (RAID A-01).
The plan below assumes three working weeks from 2026-11-30 and keeps a buffer. Re-baseline the
dates in this table once the date is known; the sequence does not change.

| ID | Milestone | Target date | Exit criteria (gate) |
|---|---|---|---|
| M0 | Kick-off | Mon 2026-11-30 | This doc pack opened as a PR |
| M1 | Design baseline | Thu 2026-12-03 | Docs PR merged; ADRs accepted or amended; data contracts frozen; tag `design-v1` |
| M2 | Data platform ready (Slice 1) | Tue 2026-12-08 | Case 1 flows Bronze → Silver → OLAP / Vector / OLTP; G1 to G7 tested; Case 4 quarantined |
| M3 | Intelligence ready (Slice 2) | Sun 2026-12-13 | Features, plans and rubrics for Cases 1 to 3; skew, leakage and fairness tests green |
| M4 | End-to-end and hardening (Slice 3) | Thu 2026-12-17 | Event-driven re-plan with diffs; orchestrated run with manifest, logs, drift report; `just check` green |
| M5 | Submission ready | Sun 2026-12-20 | Report PDF, demo video, bundle at most 8 MB; all five members sign off |
| Buffer | Contingency | 2026-12-21 to deadline | Only fixes; no new scope |

```mermaid
gantt
  title Career Compass AI delivery plan (re-baseline when the deadline is confirmed)
  dateFormat YYYY-MM-DD
  axisFormat %d %b
  section Design
  WP-0 PM and doc pack            :done, wp0, 2026-11-30, 1d
  WP-1 Requirements and CONOPS    :wp1, 2026-11-30, 3d
  WP-2 Architecture and ADRs      :wp2, 2026-12-01, 3d
  M1 Design baseline              :milestone, m1, 2026-12-03, 0d
  section Data platform
  WP-3 Synthetic data             :wp3, 2026-12-02, 3d
  WP-4 Ingestion and storage      :wp4, 2026-12-04, 4d
  WP-5 Quality gates and DPDP     :wp5, 2026-12-04, 5d
  M2 Data platform ready          :milestone, m2, 2026-12-08, 0d
  section Intelligence
  WP-6 Feature store              :wp6, 2026-12-07, 5d
  WP-7 Plan and rubric generator  :wp7, 2026-12-09, 5d
  M3 Intelligence ready           :milestone, m3, 2026-12-13, 0d
  section Integration
  WP-8 Schedule engine and events :wp8, 2026-12-11, 5d
  WP-9 Orchestration, versioning, monitoring :wp9, 2026-12-10, 7d
  WP-10 Testing and evaluation    :wp10, 2026-12-04, 13d
  M4 End-to-end                   :milestone, m4, 2026-12-17, 0d
  section Delivery
  WP-11 Report                    :wp11, 2026-12-08, 12d
  WP-12 Demo and packaging        :wp12, 2026-12-17, 3d
  M5 Submission ready             :milestone, m5, 2026-12-20, 0d
```

## 3. Ownership split

The split follows the pipeline stages and the rubric, so each person owns a coherent, markable
area end to end and the seams between people are frozen data contracts (see
[RACI §6](03-raci-and-ways-of-working.md#6-interfaces-between-owners)). Reviews are paired across
neighbouring slices.

| Owner | Areas | Rubric weight owned |
|---|---|---|
| **Niraj** (`@nirajkmr007`) | PM, SRS and RTM, architecture, orchestration, versioning, monitoring, report assembly, packaging | Versioning and orchestration 15%; CONOPS metrics |
| **Krishna** (`@krishnaranjan92`) | Feature store, plan and rubric generator, spike reuse | Feature store 20%; Plan engine 20% (plan and rubric half) |
| **Pritesh** (`@priteshdurgapal`) | Synthetic data, ingestion, storage layers, vector store, claim extraction | Pipeline 30% (ingestion and storage half) |
| **Viganesh** (`@MeganViga`) | CONOPS, quality gates, quarantine, PII, RBAC, DPDP | CONOPS 15%; Pipeline 30% (gates and governance half) |
| **Vishal** (`@kunwarvishal18`) | Schedule engine and events, test strategy, AI evaluation, demo video | Plan engine 20% (schedule half); demo part of 15% |

## 4. Work breakdown structure

Effort is in ideal hours. Each task has a Definition of Done (DoD) on top of the global DoD in
[03 RACI and ways of working](03-raci-and-ways-of-working.md#4-definition-of-done).

### WP-0 Project management (Owner: Niraj)

| Task | Description | Output | Effort | Depends on | DoD |
|---|---|---|---|---|---|
| 0.1 | Charter, WBS, RACI, RAID | `docs/00-project/` | 3 | none | Reviewed by the team |
| 0.2 | Create GitHub issues from this WBS, one per task, labelled by WP and milestone, assigned to the owner | Issues and a project board | 1 | 0.1 | Every task below has an issue and assignee |
| 0.5 | Add the three new members to CODEOWNERS and the required-approvals workflow (RAID I-04) | CI PR | 0.5 | 0.1 | Merged |
| 0.3 | Twice-weekly sync and RAID review | Updated RAID log | 0.5 per sync | none | RAID dated |
| 0.4 | Confirm submission date and evaluator Drive emails | RAID A-01 closed | 0.5 | none | Dates re-baselined |

### WP-1 Requirements and CONOPS (Owner: Viganesh for CONOPS, Niraj for SRS and RTM)

| Task | Description | Output | Effort | Depends on | DoD |
|---|---|---|---|---|---|
| 1.1 | Finalise personas, journeys, must-not-do list, run modes | [CONOPS](../01-requirements/01-conops.md) | 3 | 0.1 | Covers T1 fully |
| 1.2 | Finalise FR, NFR, AIR requirements and metrics with targets | [SRS](../01-requirements/02-srs.md) | 3 | 1.1 | All IDs used by RTM |
| 1.3 | Traceability matrix | [RTM](../01-requirements/03-traceability-matrix.md) | 1 | 1.2 | No empty cells for Must rows |

### WP-2 Architecture and ADRs (Owner: Niraj)

| Task | Description | Output | Effort | Depends on | DoD |
|---|---|---|---|---|---|
| 2.1 | C4 context, container, component; sequence flows per run mode | [Solution arch](../02-architecture/01-solution-architecture.md) | 4 | 1.2 | Reviewed at M1 |
| 2.2 | Source map, storage layers, data contracts, provenance model | [Data arch](../02-architecture/02-data-architecture.md) | 4 | 1.2 | Contracts frozen at M1 |
| 2.3 | Accept or amend ADR-0002 to ADR-0010 at the design review; each ADR is presented by the owner of the slice it affects | ADRs status Accepted | 2 | 2.1, 2.2 | Team agrees; Niraj records the decision |
| 2.4 | Spike gap analysis against branch `Krishna`; decide reuse vs rewrite per module (Krishna walks each owner through the spike code for their slice) | RTM §3 updated | 2 | 2.3 | Decision per module recorded |
| 2.5 | Repo skeleton: `src/career_compass/<stage>/` packages, config, CLI entry points, empty stage contracts | Skeleton PR | 2 | 2.3 | `just check` green |

### WP-3 Synthetic data (Owner: Pritesh; Case 4 defects with Viganesh)

| Task | Description | Output | Effort | Depends on | DoD |
|---|---|---|---|---|---|
| 3.1 | Case 1 new hire: resume, interview feedback, JD v2, Week-1 notes, leave feed | `data/synthetic/case_1/` | 2 | 2.2 | Matches contract |
| 3.2 | Case 2 promotion: current and target JD, competency matrix, 3 appraisals, 360, delivery history | `data/synthetic/case_2/` | 2 | 2.2 | Matches contract |
| 3.3 | Case 3 PoC shift: current stack, PoC brief, KT doc, meeting transcript, demo date | `data/synthetic/case_3/` | 2 | 2.2 | Matches contract |
| 3.4 | Case 4 malformed: missing JD version, exposed PII (Aadhaar, phone), contradictory fields, leakage field | `data/synthetic/case_4/` | 1 | 2.2 | Each defect labelled in `expected.yaml` |
| 3.5 | Catalogue, rubric templates, JD registry, schedule events, gold labels per case | `data/synthetic/reference/` | 3 | 2.2 | Gold labels for metrics |

### WP-4 Ingestion and storage (Owner: Pritesh)

| Task | Description | Output | Effort | Depends on | DoD |
|---|---|---|---|---|---|
| 4.1 | Source connectors (file-based) for four categories with retry, backoff, per-record isolation | `ingestion/` | 4 | 2.5, 3.x | TC-01 to TC-04, TC-09 |
| 4.2 | Bronze writer: immutable, hashed, partitioned, provenance metadata | `storage/bronze` | 2 | 4.1 | TC-05 |
| 4.3 | Silver conformance to contracts; OLAP tables in DuckDB; OLTP schema in SQLite | `storage/` | 4 | 4.2 | TC-06 |
| 4.4 | Document chunking, embeddings, vector index with metadata | `storage/vector` | 3 | 4.3 | Retrieval hit@3 at least 0.8 on gold |
| 4.5 | Claim extraction and reconciliation (`CONFIRMS / EXTENDS / CONFLICTS`) with evidence spans; LLM optional with cached responses and rule fallback | `ingestion/claims` | 5 | 4.3, 4.4 | TC-07, TC-08 |
| 4.6 | Structured audit log | `audit.jsonl` | 1 | 4.1 | Every stage writes events |

### WP-5 Quality gates and governance (Owner: Viganesh)

| Task | Description | Output | Effort | Depends on | DoD |
|---|---|---|---|---|---|
| 5.1 | Gates G1 to G7 as pure functions with versioned rule config | `quality/` | 5 | 4.3 | TC-10 to TC-17 |
| 5.2 | Severity routing: BLOCK to Quarantine, FALLBACK with flag, WARN | `quality/router` | 2 | 5.1 | TC-18, TC-19 |
| 5.3 | PII detection (regex plus checksum, optional NER), masking, pseudonymisation | `quality/pii` | 3 | 5.1 | NFR-04 scan clean |
| 5.4 | RBAC access matrix and field-level filtering on outputs | `governance/rbac` | 2 | 5.3 | TC-52, TC-53 |
| 5.5 | DPDP controls: purpose and consent metadata, retention class, erasure command | `governance/dpdp` | 2 | 5.3 | TC-54, TC-55 |
| 5.6 | Quality and quarantine report | `quality_report.md` | 1 | 5.2 | Shown in demo |

### WP-6 Feature store (Owner: Krishna)

| Task | Description | Output | Effort | Depends on | DoD |
|---|---|---|---|---|---|
| 6.1 | Feature registry YAML (name, version, entity, source, formula, safeguards) | `features/registry.yaml` | 2 | 2.2 | Matches [feature spec](../03-data-and-ai/02-feature-specification.md) |
| 6.2 | Shared transformation library for fitment, gap, stack delta, readiness | `features/transforms` | 5 | 6.1, 4.3 | TC-20, TC-21 |
| 6.3 | Capacity features from schedule signals | `features/capacity` | 2 | 6.2 | TC-22 |
| 6.4 | Offline store (DuckDB, point-in-time) and online store (SQLite, latest) materialisation | `features/store` | 3 | 6.2 | TC-28 |
| 6.5 | Skew check, leakage guard, fairness invariance check | `features/safeguards` | 3 | 6.4 | TC-23 to TC-27 |

### WP-7 Plan and rubric generator (Owner: Krishna)

| Task | Description | Output | Effort | Depends on | DoD |
|---|---|---|---|---|---|
| 7.1 | Module candidate selection from gaps (exact skill map plus vector retrieval fallback) | `generation/select` | 3 | 6.4, 4.4 | TC-30 |
| 7.2 | Prerequisite closure and topological ordering, track policies | `generation/plan` | 3 | 7.1 | TC-31 to TC-33 |
| 7.3 | Rubric builder: task, criteria and weights, threshold, reviewer | `generation/rubric` | 3 | 7.2 | TC-34, TC-35 |
| 7.4 | Rationale per item; draft status; OLTP write | `generation/explain` | 2 | 7.2 | TC-36, TC-50 |

### WP-8 Schedule engine and events (Owner: Vishal)

| Task | Description | Output | Effort | Depends on | DoD |
|---|---|---|---|---|---|
| 8.1 | Capacity-aware scheduler (weekly hours, Monday start, checkpoints) | `scheduling/engine` | 4 | 7.2 | TC-40, TC-41 |
| 8.2 | Event contract, event log, listener, idempotency keys | `scheduling/events` | 3 | 8.1 | TC-42, TC-43 |
| 8.3 | Re-plan, plan versioning, timeline diff, rollback | `scheduling/diff` | 3 | 8.2 | TC-44, TC-45 |
| 8.4 | At-risk detection and mitigation proposals | `scheduling/risk` | 2 | 8.3 | TC-46 |
| 8.5 | Before and after report for Cases 1 to 3 | `before_after.md` | 1 | 8.3 | TC-47 |

### WP-9 Orchestration, versioning, monitoring (Owner: Niraj)

| Task | Description | Output | Effort | Depends on | DoD |
|---|---|---|---|---|---|
| 9.1 | DAG runner with stage contracts, retries, failure isolation, stage logs | `orchestration/` | 4 | 4.x, 5.x | TC-63, TC-64 |
| 9.2 | Run modes: `batch`, `on-demand --case`, `listen --events` | CLI | 2 | 9.1 | TC-60 |
| 9.3 | Run manifest with data hashes and versions of rules, features, prompts, catalogue, planner; lineage events | `manifest.json`, `lineage.jsonl` | 3 | 9.1 | TC-61, TC-62 |
| 9.4 | Monitoring metrics and drift triggers with baseline | `monitoring/`, `drift_report.md` | 3 | 9.3 | TC-65, TC-66 |

### WP-10 Testing and evaluation (Owner: Vishal; every owner writes the tests for their slice)

| Task | Description | Output | Effort | Depends on | DoD |
|---|---|---|---|---|---|
| 10.1 | Test harness, fixtures from synthetic data | `tests/` | 2 | 3.x | Runs in `just test` |
| 10.2 | Unit and contract tests per WP (written with the code) | `tests/unit` | in WPs | per WP | Per WP DoD |
| 10.3 | AI evaluation: gap recall and precision, plan relevance, extraction F1 against gold labels | `eval/` and `eval_report.md` | 3 | 7.x | Targets in SRS §6 |
| 10.4 | End-to-end acceptance tests and NFR checks (latency, reproducibility, PII scan) | `tests/e2e` | 3 | 9.x | TC-70 to TC-74 |

### WP-11 Report (Owner: Niraj; each member writes the sections for their slice)

| Task | Description | Output | Effort | Depends on | DoD |
|---|---|---|---|---|---|
| 11.1 | Report skeleton mapped to rubric | `report/` | 1 | M1 | See [submission plan](../06-delivery/01-submission-plan.md) |
| 11.2 | Section drafts lifted from these docs, with real outputs and screenshots | Sections | 8 | M3 | Each owner writes own sections |
| 11.3 | Diagrams exported, tool justification table, trade-offs, limitations | Figures | 3 | 11.2 | All diagrams legible in PDF |
| 11.4 | Final PDF build and peer review | `Career-Compass-AI-Report.pdf` | 2 | M4 | All five approve |

### WP-12 Demo and packaging (Owner: Vishal for demo, Niraj for packaging)

| Task | Description | Output | Effort | Depends on | DoD |
|---|---|---|---|---|---|
| 12.1 | Demo script with timings | [Submission plan §3](../06-delivery/01-submission-plan.md) | 1 | M3 | Rehearsed under 5 min |
| 12.2 | Record and edit video | MP4 | 3 | M4 | 5 min or less, readable text |
| 12.3 | Bundle by stage, size check, Drive fallback with evaluator access | ZIP or link doc | 2 | 11.4, 12.2 | TC-74 |

**Total estimate:** about 140 ideal hours of build work, plus about 15 hours of coordination for a
five-person team. That is roughly 30 hours per person over three weeks, or about 10 hours a week,
which is realistic for part-time students. The main risk shifts from capacity to integration
(RAID R-07, R-11); the scope levers in §6 still apply.

## 5. Critical path

`2.2 Data contracts` → `3.x Synthetic data` → `4.3 Silver` → `6.2 Transforms` → `7.2 Plan` →
`8.3 Re-plan and diff` → `9.1 Orchestration` → `12.2 Demo video`.

Anything on this path that slips by more than a day triggers a RAID review and a scope cut from
the Could and Should list first.

## 6. Scope priority if time runs short

Cut in this order, from the bottom: FR-40 viewer → LLM claim extraction (keep rule fallback) →
real embeddings (keep TF-IDF) → FR-24 erasure command (keep design) → FR-34 mitigation proposals.
Never cut: Case 4 quarantine, leakage and fairness tests, prerequisite ordering, event-driven diff, run manifest.
