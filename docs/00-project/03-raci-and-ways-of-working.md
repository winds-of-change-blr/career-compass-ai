# 00.3 RACI and Ways of Working

## 1. Team and roles

Five members, each owning one coherent, markable slice of the pipeline end to end. Naming the
role makes accountability clear; everyone still reviews and contributes outside their slice.

| Member | GitHub | Primary role | Owns (work packages) |
|---|---|---|---|
| Niraj Kumar | `@nirajkmr007` | Project manager, solution architect | WP-0 PM, WP-1 SRS and RTM, WP-2 architecture, WP-9 orchestration, versioning and monitoring, WP-11 report assembly, WP-12.3 packaging |
| Krishna Ranjan | `@krishnaranjan92` | AI / ML lead | WP-6 feature store, WP-7 plan and rubric generator; owner of the existing spike |
| Pritesh Durgapal | `@priteshdurgapal` | Data engineer | WP-3 synthetic data, WP-4 ingestion, storage layers, vector store and claim extraction |
| Viganesh SM | `@MeganViga` | Data governance lead, product owner proxy | WP-1.1 CONOPS, WP-5 quality gates, PII, RBAC and DPDP |
| Vishal Kunwar | `@kunwarvishal18` | Scheduling engineer and QA lead | WP-8 schedule engine and events, WP-10 test and evaluation, WP-12.1 and 12.2 demo video |

Backups (cover when the owner is unavailable, RAID R-09): Niraj ↔ Pritesh for the data platform,
Krishna ↔ Vishal for features, generation and scheduling, Viganesh ↔ Niraj for governance and CONOPS.

## 2. RACI matrix

**R** Responsible (does the work), **A** Accountable (owns the outcome, exactly one per row),
**C** Consulted, **I** Informed.

| Deliverable / activity | Niraj | Krishna | Pritesh | Viganesh | Vishal |
|---|---|---|---|---|---|
| Charter, WBS, RAID | A/R | C | C | C | C |
| CONOPS (personas, journeys, must-not-do) | C | C | I | A/R | C |
| SRS and traceability matrix | A/R | C | C | R | C |
| Success metrics and targets | A/R | C | I | R | C |
| Solution and data architecture | A/R | C | R | C | C |
| ADRs (decided at design review) | A | R | R | R | R |
| Synthetic data (four cases, gold labels) | C | C | A/R | R (Case 4 defects) | C |
| Ingestion and storage layers | C | I | A/R | C | I |
| Claim extraction and reconciliation | C | C | A/R | I | I |
| Quality gates, quarantine | C | I | C | A/R | I |
| PII, RBAC, DPDP controls | C | I | C | A/R | I |
| Feature store and safeguards | C | A/R | C | C | C |
| Plan and rubric generator | C | A/R | I | C | C |
| Schedule engine and events | C | C | I | I | A/R |
| Orchestration, versioning, monitoring | A/R | C | C | I | C |
| Test strategy and AI evaluation | C | R | R | R | A/R |
| Report PDF | A/R | R (own sections) | R (own sections) | R (own sections) | R (own sections) |
| Demo video | C | R | C | C | A/R |
| Submission bundle and Drive sharing | A/R | I | C | I | C |

## 3. Definition of Ready (before a task starts)

- The task has a GitHub issue linked to a WP and to requirement IDs, with an assignee.
- Inputs exist (data contract, upstream interface, synthetic data) or are stubbed.
- Acceptance tests (TC IDs) are named.

## 4. Definition of Done (every task)

- Code is in `src/career_compass/<stage>/` with type hints; `just check` passes (ruff, mypy, pytest).
- Tests for the TC IDs in the WBS pass. New behaviour has new tests.
- No real personal data, secrets or `.env` contents committed.
- Versions bumped where behaviour changed (rules, features, prompts, catalogue, planner).
- The relevant doc and the traceability matrix are updated in the same PR.
- At least one reviewer from outside the author's slice approved, plus any approvals CODEOWNERS requires.

## 5. Branching, commits and reviews

- `main` is protected: no direct commits (pre-commit hook and ruleset). Approvals follow
  CODEOWNERS and the required-approvals workflow, which today name only Niraj and Krishna
  (RAID I-04 tracks extending them to all five).
- Branch names: `<type>/<short-name>`, for example `feat/quality-gates`, `docs/pre-implementation-pack`.
- Conventional Commits with stage scopes, as in `.gitmessage`: `feat(feature-store): add stack delta`.
- Open PRs with `just pr`; fill the PR template including "Pipeline stage affected".
- Small PRs: one task or one slice. Squash merge.
- Review pairing by default: Pritesh ↔ Viganesh (data platform and gates), Krishna ↔ Vishal
  (features, generation, scheduling), Niraj reviews anything touching contracts, orchestration or the RTM.
- Tag milestones: `design-v1` at M1, `v0.1.0` at M4, `v1.0.0` at submission.

## 6. Interfaces between owners

Five people working in parallel means the seams matter more than the code inside each slice.
Each seam is a frozen data contract (M1) with a named producer and consumer.

| Seam | Producer | Consumer | Contract |
|---|---|---|---|
| Synthetic files → Bronze | Pritesh (WP-3) | Pritesh (WP-4) | Case `manifest.yaml`, source contracts |
| Bronze → gates | Pritesh | Viganesh | Bronze envelope |
| Gates → Silver | Viganesh | Pritesh, Krishna | Silver entity contracts, gate result |
| Silver and claims → features | Pritesh | Krishna | `Evidence`, `Claim`, `RoleJD`, `Employee` |
| Online features → generator and scheduler | Krishna | Krishna, Vishal | Feature store API (`get_online`) |
| Plan → scheduler | Krishna | Vishal | `Plan`, `PlanItem` |
| Schedule events → listener | Pritesh (ingest) | Vishal | `ScheduleEvent` |
| Every stage → orchestrator | All | Niraj | `run(ctx, inputs) -> StageResult` |

## 7. Cadence

| Ceremony | When | Length | Who | Output |
|---|---|---|---|---|
| Kick-off and design review | M0 and M1 | 60 min | All | ADRs accepted, contracts frozen, owners confirmed |
| Sync | Twice a week (suggest Wed and Sun) | 20 min | All | Board updated, RAID reviewed, blockers named |
| Integration check | Day after each sync | 15 min | Niraj plus the owners of any seam that changed | End-to-end run on the current slice |
| Slice demo | End of each slice (M2, M3, M4) | 20 min | All | Working run on the slice cases, issues raised |
| Retro | After M4 | 15 min | All | What to change for the final push |
| Demo dry run | Before recording | 15 min | Vishal plus one other | Timed under 5 minutes |

## 8. Tools

| Purpose | Tool |
|---|---|
| Code, reviews, issues, board | GitHub (`winds-of-change-blr/career-compass-ai`) |
| Environment and tasks | `uv`, `just` |
| Docs and diagrams | Markdown and Mermaid in `docs/` |
| Report | Markdown to PDF (Pandoc or a Markdown PDF export) |
| Chat | Existing team channel |
