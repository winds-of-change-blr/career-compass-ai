# 00.1 Project Charter

| Field | Value |
|---|---|
| Project | Career Compass AI: End-to-End Data and Feature Pipeline for an AI-Enabled L&D System |
| Course | BITS Pilani M.Tech WILP 2026, Architecting AI Systems, Assignment 1 (EC1, weight 10) |
| Client (simulated) | Enterprise L&D and Talent Platform Team |
| Assessor (actual) | Course professors and learning facilitators |
| Team (5) | Niraj Kumar (`@nirajkmr007`, PM and architect), Krishna Ranjan (`@krishnaranjan92`), Pritesh Durgapal (`@priteshdurgapal`), Viganesh SM (`@MeganViga`), Vishal Kunwar (`@kunwarvishal18`) |
| Repository | `winds-of-change-blr/career-compass-ai` |
| Charter date | 2026-11-30 |
| Submission date | Per the course announcement (to be confirmed, see RAID A-01) |

## 1. Problem statement

L&D teams run static, generic catalogues that do not match what a role actually demands day to day.
The client wants a system that builds a personalised, prerequisite-ordered learning plan for three
employee transitions (new-hire onboarding, internal promotion, temporary work-stack or PoC shift),
attaches objective evaluation criteria to each module, and re-plans automatically when the
employee's work schedule changes. Recommendations must be accurate, fair, auditable, and free of
data leakage and training-serving skew.

## 2. Objectives

| ID | Objective | Measured by |
|---|---|---|
| O-1 | Design and document an end-to-end, governed data and feature architecture for the three tracks | Architecture and Pipeline Report (PDF) covering all six brief tasks |
| O-2 | Demonstrate a working prototype from ingestion to event-driven re-planning | End-to-end run log and demo video, at most 5 minutes |
| O-3 | Prove that quality gates protect the pipeline | Case 4 (malformed) lands in quarantine with a reason code; Cases 1 to 3 pass |
| O-4 | Prove that features are consistent online and offline and leakage-free | Skew check report and leakage tests in the test suite |
| O-5 | Score as high as possible against the published rubric | Traceability matrix shows every rubric line covered by a design section, a test and a demo moment |

## 3. Scope

### In scope

- CONOPS for the three journeys: personas, human-in-the-loop posture, run modes, must-not-do list, metrics.
- Ingestion of four data categories: employee and role profiles, learning and rubric catalogues,
  schedule and workload signals, ad hoc documents (transcripts, KT documents, meeting notes).
- Multi-layer storage: Bronze, Silver, OLAP warehouse, vector or document store, OLTP store, plus Quarantine.
- Quality gates: schema, mandatory fields, stale JD or rubric versions, contradictory feedback,
  missing schedule feeds, PII detection and masking, with quarantine and fallback routing.
- DPDP-aligned privacy controls and role-based access.
- Feature engineering for fitment, gap, stack delta, and schedule capacity, in one shared
  transformation library served from a feature store with offline and online views.
- Plan and rubric generation per track, and an event-driven schedule recalculation with a versioned diff.
- Versioning of data, features, rules or prompts, and plans; orchestration; logging; drift triggers.
- Synthetic data for four cases, report, demo video, submission bundle.

### Out of scope

- Real employee data, real HRMS or calendar integrations, production deployment, SSO.
- A user interface beyond CLI output and generated Markdown or HTML reports (an optional thin viewer is a stretch goal).
- Model training on outcome labels. The prototype uses rules, scoring and retrieval; the design
  describes how a learned model would be trained safely later.
- Any automated decision on promotion, probation, hiring or performance.

## 4. Deliverables

| ID | Deliverable | Format | Brief reference |
|---|---|---|---|
| D-1 | Prototype and workflow assets, organised by pipeline stage | Repository folders and a zipped bundle | Submission requirements |
| D-2 | Architecture and Pipeline Report | PDF | Tasks 1 to 6 |
| D-3 | Demo walkthrough | Video, 5 minutes or less | Submission requirements |
| D-4 | Synthetic dataset, four cases minimum | JSON, Markdown and text files | Additional instructions |
| D-5 | Execution logs and sample outputs (before and after disruption) | JSONL logs, Markdown reports | Tasks 5 and 6 |
| D-6 | Submission bundle, 8 MB or less, or a document with shared Drive links | ZIP or PDF with links | Submission format |

## 5. Constraints

- **Size.** Bundle of 8 MB or less, otherwise a Drive link with access for all evaluators.
- **Time.** Group work by five part-time students alongside full-time jobs, so coordination across
  slices (frozen contracts, integration checks) matters as much as individual effort.
- **Tools.** Free to choose, but every choice must be justified (ADRs feed the report).
- **Environment.** Must run on a laptop, offline, with one command, so the demo is reliable.
- **Privacy.** Synthetic data only. No real names, emails or identifiers.

## 6. Success criteria and acceptance

The project is accepted by the team when all of the following hold:

1. Every requirement marked Must in the SRS has a passing test or a demonstrated output.
2. One command runs the full pipeline over the four cases and produces the run manifest, logs,
   quarantine report, plans, rubrics and before and after diffs.
3. The report covers every rubric line, and the traceability matrix has no empty cells for Must items.
4. The demo shows quality gates (pass vs quarantine), plans and rubrics for all three tracks, and a
   live schedule change re-planning a timeline, inside 5 minutes.
5. All five members have signed off the final PR and the bundle size has been checked.

## 7. Stakeholders

| Stakeholder | Interest | Engagement |
|---|---|---|
| Course evaluators | Marks against the rubric | Final submission |
| Niraj | Delivery, architecture, orchestration and versioning, report | Daily |
| Krishna | Feature store, plan and rubric generation | Daily |
| Pritesh | Synthetic data, ingestion and storage layers | Daily |
| Viganesh | CONOPS, quality gates, privacy and DPDP | Daily |
| Vishal | Schedule engine, testing and evaluation, demo | Daily |
| Simulated client personas (employee, manager, L&D partner, SME) | Represented in CONOPS | Through design reviews |

## 8. High-level milestones

See [WBS and milestones](02-wbs-and-milestones.md) for the full plan.

| Milestone | Exit criterion |
|---|---|
| M0 Kick-off | Charter and doc pack merged |
| M1 Design baseline | Requirements, architecture and ADRs reviewed and tagged `design-v1` |
| M2 Data platform ready | Ingestion, storage layers and quality gates pass their tests on four cases |
| M3 Intelligence ready | Feature store, plan and rubric generator, schedule engine pass their tests |
| M4 End-to-end and hardening | Orchestrated run, versioning, monitoring, logs |
| M5 Submission | Report PDF, demo video and bundle submitted |

## 9. Approval

| Role | Name | Decision | Date |
|---|---|---|---|
| PM and architect | Niraj Kumar | | |
| AI / ML lead | Krishna Ranjan | | |
| Data engineer | Pritesh Durgapal | | |
| Governance lead | Viganesh SM | | |
| Scheduling and QA lead | Vishal Kunwar | | |
