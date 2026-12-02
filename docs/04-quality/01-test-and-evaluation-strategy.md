# 04.1 Test and Evaluation Strategy

Follows the ISO/IEC/IEEE 29119 idea of a strategy plus traceable test cases, extended with
AI-specific evaluation (data checks, invariance and fairness tests, gold-label metrics), as is now
standard for ML systems.

## 1. Test levels

| Level | What | Tooling | When |
|---|---|---|---|
| Static | Lint, format, types | ruff, mypy (`just lint`) | Every commit (pre-commit) and PR |
| Contract | Pydantic contracts accept good and reject bad fixtures | pytest | With each contract |
| Unit | Pure functions: gates, transforms, planner, scheduler, differ | pytest | With each task |
| Component | One stage end to end on fixture data, with real embedded stores in a temp dir | pytest, `tmp_path` | Per WP |
| AI evaluation | Gold-label metrics, invariance, leakage, skew | pytest plus `eval/` report | Per slice |
| End to end | Full run over four cases plus events; outputs compared with golden files | pytest `tests/e2e` | M2, M3, M4 and before submission |
| NFR | Latency, reproducibility, PII scan, bundle size | pytest and scripts | M4 and before submission |
| Acceptance | Demo checklist against the brief and rubric | Manual, scripted | Dry runs |

Entry criterion for a PR: tests for its TC IDs exist and pass. Exit criterion for M4: all Must TCs pass.

## 2. Test case catalogue

| TC | Requirement | Check | Level |
|---|---|---|---|
| TC-01 | FR-03 | Profile files for Cases 1 to 3 ingest to Bronze with correct contracts | Component |
| TC-02 | FR-04 | Catalogue and rubric templates ingest with version | Component |
| TC-03 | FR-05 | Schedule events ingest to the event log | Component |
| TC-04 | FR-06 | Ad hoc documents (KT doc, transcript, notes) ingest and link to the case | Component |
| TC-05 | FR-08, FR-09 | Bronze envelopes have hash and provenance; re-ingesting is a no-op; Bronze files are never modified | Unit |
| TC-06 | FR-10 to FR-13 | After a run, each layer has the expected tables or collections and row counts | Component |
| TC-07 | FR-14 | Claim extraction on Case 1 notes and Case 3 transcript matches gold claims (F1 at least 0.8) | AI eval |
| TC-08 | FR-14 | Relations `CONFIRMS / EXTENDS / CONFLICTS` match gold; every claim has a span that maps back to the source text | AI eval |
| TC-09 | FR-07 | Simulated transient failure retries then succeeds; permanent failure isolates the record; audit events written | Unit |
| TC-10 | FR-15 | G1 rejects bad enum and wrong types | Unit |
| TC-11 | FR-16 | G2 rejects missing mandatory fields per track | Unit |
| TC-12 | FR-17 | G3 remaps superseded JD and blocks unknown version | Unit |
| TC-13 | FR-18 | G4 flags strength-gap contradiction and blocks bandwidth over capacity | Unit |
| TC-14 | FR-19 | G5 applies default bandwidth and sets `ASSUMED_CAPACITY` | Unit |
| TC-15 | FR-20 | G6 detects email, phone, Aadhaar (checksum), PAN, health terms; masks structured, blocks free-text high risk | Unit |
| TC-16 | FR-21 | G7 strips outcome fields and logs | Unit |
| TC-17 | FR-31 | E1 rejects events for unknown cases and invalid windows | Unit |
| TC-18 | FR-22 | Case 4 lands in Quarantine with every expected reason code; no Silver rows; no plan | E2E |
| TC-19 | FR-22 | FALLBACK and WARN records reach Silver with flags | Component |
| TC-20 | FR-25 | Fitment and gap formulas match hand-computed values for Case 1 | Unit |
| TC-21 | FR-25 | Stack delta and readiness gap match hand-computed values for Cases 2 and 3 | Unit |
| TC-22 | FR-26 | Weekly hours reflect leave, crunch and bandwidth change correctly | Unit |
| TC-23 | AIR-01 | Generator and scheduler read features only through the store API | Static or unit |
| TC-24 | AIR-01 | Skew check passes normally and fails on an injected offline or online mismatch | Unit |
| TC-25 | AIR-02 | Features at an earlier `as_of` exclude later evidence; outcome fields never appear in feature rows | AI eval |
| TC-26 | AIR-03 | Lineage check: no G-FIT feature reads a G-CAP source | Unit |
| TC-27 | AIR-03 | Adding leave and shift events leaves G-FIT values, module set and thresholds identical | AI eval |
| TC-28 | FR-27 | Registry and stored rows agree on version; offline table is append-only by `as_of` | Unit |
| TC-30 | FR-28 | Selected modules cover gold gaps (gap recall at least 0.9, plan relevance at least 0.8) | AI eval |
| TC-31 | FR-28 | No prerequisite violations in any plan or plan version | Unit (property-based) |
| TC-32 | FR-28 | Mastered skills are not scheduled | Unit |
| TC-33 | NFR-01 | Same inputs produce byte-identical plans | Unit |
| TC-34 | FR-29 | Every item has deliverable, criteria with weights summing to 100, threshold, reviewer, checkpoint | Unit |
| TC-35 | FR-29, AIR-03 | Threshold depends only on track | Unit |
| TC-36 | FR-30 | Every item has a rationale with at least one evidence reference | Unit |
| TC-40 | FR-31 | Scheduler respects weekly hours and Monday start | Unit |
| TC-41 | FR-31 | Leave weeks have zero progress; checkpoints skip zero-hour weeks | Unit |
| TC-42 | FR-33 | Applying the same event twice creates no new version | Unit |
| TC-43 | FR-31 | Events apply in `received_on` order; effective from next Monday | Unit |
| TC-44 | FR-32 | Diff lists every changed module with correct shift days | Unit |
| TC-45 | FR-33 | Rollback re-activates the earlier version as a new version | Unit |
| TC-46 | FR-34 | At-risk set when finish passes deadline; mitigations proposed, not applied | Unit |
| TC-47 | FR-35 | Before and after report produced for Cases 1 to 3 and matches golden file | E2E |
| TC-50 | AIR-04 | No output has an approved, promote, fail or similar decision status; all start as draft | Unit |
| TC-51 | AIR-04 | Review state machine allows approve or edit only by permitted roles | Unit |
| TC-52 | FR-23 | Employee view hides interview notes and leave reasons; manager view shows windows only | Unit |
| TC-53 | FR-23 | SME sees only assigned modules | Unit |
| TC-54 | FR-24 | Erasure removes the pseudonym from Silver, OLAP, OLTP, vector store and logs the erasure | Component |
| TC-55 | NFR-04 | PII scan over Silver, OLAP, OLTP, logs and reports finds nothing | E2E |
| TC-60 | FR-02 | Batch, on-demand and listen modes each run and produce expected outputs | E2E |
| TC-61 | FR-36 | Manifest lists input hashes and versions of rules, features, prompts, catalogue, planner, embedding model | Unit |
| TC-62 | NFR-01 | Two runs with identical inputs give the same `run_id` and plan hashes | E2E |
| TC-63 | NFR-05 | A failing stage for one case does not stop the others; run status reflects partial failure | Component |
| TC-64 | FR-37 | Each stage writes start, end, duration, outcome log lines; retries logged | Component |
| TC-65 | FR-38 | Drift triggers fire on a second batch with a new JD version and new tech stack | Component |
| TC-66 | FR-38, AIR-03 | Fairness parity report shows no gap-score difference across leave and shift groups | AI eval |
| TC-70 | All Must | Full run over the four cases plus events matches golden outputs | E2E |
| TC-71 | NFR-02 | Event re-plan p95 under 2 s over 20 repetitions | NFR |
| TC-72 | SRS §6 | Evaluation report computes every prototype metric | AI eval |
| TC-73 | Demo | Scripted dry run under 5 minutes covering every demo moment | Acceptance |
| TC-74 | NFR-08 | Bundle size at most 8 MB | NFR |

## 3. AI evaluation approach

- **Gold labels.** Each synthetic case has `expected.yaml` with gaps, claims and relations, modules,
  gate results. Metrics are computed by `eval/run_eval.py` into `eval_report.md`.
- **Invariance tests.** Perturb only protected or capacity inputs (leave, shift, name, gender-coded
  words) and assert outputs that must not change do not change.
- **Directional tests.** Increase a gap's severity and assert the module moves earlier or is added.
- **Property-based tests.** Random DAGs and capacities (Hypothesis) to assert no prerequisite
  violations and monotonic finish dates when capacity drops.
- **Reproducibility.** Golden-file comparisons for plans and diffs; LLM path tested against cached responses.

## 4. Test data and environments

- Fixtures come only from `data/synthetic/`; no real data anywhere.
- Every test that writes uses a temp workspace; no shared state between tests.
- The clock is injected (`as_of`), never the system time.

## 5. Defect management

Defects are GitHub issues labelled `bug` and the WP, with the failing TC ID. A failing Must TC
blocks the milestone gate.
