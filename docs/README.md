# Career Compass AI: Project Documentation Pack

This folder is the pre-implementation baseline for Career Compass AI, our submission for
BITS Pilani M.Tech WILP "Architecting AI Systems", Assignment 1 (EC1, 10 marks).

The pack follows a modern, AI-aware SDLC: we frame the problem and agree the requirements,
design the architecture and the data and AI components, decide tooling through ADRs, plan the
tests and evaluation, and only then build. Every requirement traces back to a task in the
brief and to a line of the marking rubric, so nothing we build is unmarked and nothing marked
is left unbuilt.

The original brief is in [`assignment/Assignment 1.docx`](assignment/Assignment%201.docx).

## Team

| Member | GitHub | Owns |
|---|---|---|
| Niraj Kumar | `@nirajkmr007` | PM, requirements, architecture, orchestration and versioning, report |
| Krishna Ranjan | `@krishnaranjan92` | Feature store, plan and rubric generator |
| Pritesh Durgapal | `@priteshdurgapal` | Synthetic data, ingestion, storage layers |
| Viganesh SM | `@MeganViga` | CONOPS, quality gates, privacy and DPDP |
| Vishal Kunwar | `@kunwarvishal18` | Schedule engine, testing and evaluation, demo |

Full roles, RACI and backups are in [00.3](00-project/03-raci-and-ways-of-working.md).

## How to use this pack

1. Read the charter and the CONOPS first. They fix scope and the "must-not-do" boundaries.
2. Read the SRS and the traceability matrix. Every work item in the WBS points to a requirement ID.
3. Read the architecture docs and the ADRs before writing code. ADRs marked **Proposed** are
   decided at the architecture review (milestone M1).
4. Pick up tasks from the WBS. Each task has an owner, inputs, outputs and a Definition of Done.

## Document index

| # | Document | Purpose | Owner | Status |
|---|---|---|---|---|
| **00** | **Project management** | | | |
| 00.1 | [Project charter](00-project/01-project-charter.md) | Objectives, scope, constraints, success criteria | Niraj | Draft |
| 00.2 | [WBS, milestones and task breakdown](00-project/02-wbs-and-milestones.md) | Work packages, owners, dependencies, schedule | Niraj | Draft |
| 00.3 | [RACI and ways of working](00-project/03-raci-and-ways-of-working.md) | Roles, branching, Definition of Ready / Done, cadence | Niraj | Draft |
| 00.4 | [RAID log](00-project/04-raid-log.md) | Risks, assumptions, issues, dependencies | Niraj | Living |
| **01** | **Requirements** | | | |
| 01.1 | [Concept of Operations (CONOPS)](01-requirements/01-conops.md) | Personas, journeys, human-AI posture, run modes | Viganesh | Draft |
| 01.2 | [Software Requirements Specification](01-requirements/02-srs.md) | FR, NFR, data and AI requirements, metrics | Niraj | Draft |
| 01.3 | [Traceability matrix](01-requirements/03-traceability-matrix.md) | Brief task → requirement → design → test → deliverable → rubric | Niraj | Living |
| **02** | **Architecture** | | | |
| 02.1 | [Solution architecture](02-architecture/01-solution-architecture.md) | C4 views, run modes, sequence flows, tech stack | Niraj | Draft |
| 02.2 | [Data architecture](02-architecture/02-data-architecture.md) | Sources, ingestion, storage layers, contracts, provenance | Pritesh | Draft |
| 02.3 | [Architecture Decision Records](02-architecture/adr/README.md) | One record per significant decision | All (per slice) | Proposed |
| **03** | **Data and AI design** | | | |
| 03.1 | [Data quality and governance (DPDP)](03-data-and-ai/01-data-quality-and-governance.md) | Quality gates, quarantine, PII, RBAC, DPDP controls | Viganesh | Draft |
| 03.2 | [Feature specification](03-data-and-ai/02-feature-specification.md) | Feature catalogue, formulas, skew, leakage and fairness safeguards | Krishna | Draft |
| 03.3 | [Plan, rubric and schedule engine design](03-data-and-ai/03-plan-and-schedule-engine.md) | Plan generation, evaluation criteria, event-driven recalculation | Krishna, Vishal | Draft |
| 03.4 | [Synthetic data specification](03-data-and-ai/04-synthetic-data-spec.md) | The four mandatory cases and supporting catalogues | Pritesh | Draft |
| 03.5 | [AI system card](03-data-and-ai/05-ai-system-card.md) | Intended use, limits, fairness, human oversight | Krishna | Draft |
| **04** | **Quality** | | | |
| 04.1 | [Test and evaluation strategy](04-quality/01-test-and-evaluation-strategy.md) | Test levels, acceptance tests, AI evaluation, demo checks | Vishal | Draft |
| **05** | **Operations** | | | |
| 05.1 | [Versioning, orchestration and observability](05-operations/01-versioning-orchestration-observability.md) | Lineage, DAG, logging, drift and continual-learning triggers | Niraj | Draft |
| **06** | **Delivery** | | | |
| 06.1 | [Submission plan](06-delivery/01-submission-plan.md) | Report outline, demo script, packaging under 8 MB | Niraj, Vishal | Draft |

## Document conventions

- **IDs.** Requirements use `FR-xx`, `NFR-xx`, `AIR-xx` (AI-specific), `MND-xx` (must-not-do).
  Work packages use `WP-x` with tasks `x.y`. Risks, assumptions, issues and dependencies use
  `R-xx`, `A-xx`, `I-xx`, `D-xx`. Decisions use `ADR-xxxx`. Tests use `TC-xx`.
- **Status.** Draft → Reviewed (approved PR) → Baselined (tagged at M1).
  After baselining, changes go through a PR that also updates the traceability matrix.
- **Diagrams.** Mermaid, inline, so GitHub renders them and they diff cleanly. Export to PNG
  for the PDF report.
- **Ownership.** The owner keeps a document current. PRs are reviewed per the RACI pairing and CODEOWNERS.
