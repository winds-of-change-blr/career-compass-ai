# 00.4 RAID Log (Risks, Assumptions, Issues, Dependencies)

Living document. Review at every sync. Score: Probability (P) and Impact (I) from 1 to 3; Exposure = P × I.

## Risks

| ID | Risk | P | I | Exp. | Mitigation | Owner | Status |
|---|---|---|---|---|---|---|---|
| R-01 | Scope too large for a part-time team before the deadline | 2 | 3 | 6 | Vertical slices; scope cut order in WBS §6; reuse the spike where it fits | Niraj | Open |
| R-02 | Design and code drift apart, so the report describes things the prototype does not do | 2 | 3 | 6 | Docs-as-code; RTM updated in each PR; report lifted from docs and real outputs | Niraj | Open |
| R-03 | Bundle exceeds 8 MB (models, video, DuckDB files) | 2 | 2 | 4 | No model weights or DBs in the bundle; video via Drive; size check TC-74 | Niraj | Open |
| R-04 | LLM or embedding model unavailable or non-deterministic during demo | 2 | 3 | 6 | ADR-0009: cached responses and rule or TF-IDF fallback; demo runs offline | Pritesh | Open |
| R-05 | Demo runs over 5 minutes | 2 | 2 | 4 | Scripted, timed dry runs; pre-run batch, live only the event | Vishal | Open |
| R-06 | Leakage or fairness safeguards claimed but not demonstrable | 2 | 3 | 6 | Dedicated tests TC-23 to TC-27 and a visible skew and fairness report | Krishna | Open |
| R-07 | Integration late because five people build stages in isolation | 3 | 3 | 9 | Frozen data contracts at M1 with named producer and consumer (RACI §6); integration check after each sync; Slice 1 runs end to end by M2 | Niraj | Open |
| R-08 | Synthetic data too thin to show gaps, conflicts or drift | 2 | 2 | 4 | Synthetic data spec with labelled defects and gold labels | Pritesh | Open |
| R-09 | One member unavailable for several days | 2 | 2 | 4 | Named backups per slice (RACI §1); paired reviews spread knowledge | Niraj | Open |
| R-11 | Inconsistent style and depth across report sections written by five people | 2 | 2 | 4 | Report template and section word budgets (submission plan §2); Niraj does a single editing pass | Niraj | Open |
| R-12 | Unclear ownership at the seams leads to duplicate or missing work | 2 | 2 | 4 | One accountable owner per row in the RACI; every issue has one assignee | Niraj | Open |
| R-10 | Public repo exposes something sensitive | 1 | 3 | 3 | Synthetic data only; `.env` ignored; PR checklist item | Niraj | Open |

## Assumptions

| ID | Assumption | Validate by | Status |
|---|---|---|---|
| A-01 | Submission date allows about three weeks from 2026-11-30 | Course announcement | Open, re-baseline WBS when known |
| A-02 | Evaluators accept a CLI and generated Markdown or HTML outputs as the prototype; no web UI needed | Brief says "any tools, formats" | Accepted |
| A-03 | Local, file-based stand-ins (DuckDB, SQLite, local vector index) are acceptable if the production mapping is described | Brief: "any tools, justified" | Accepted |
| A-04 | One person in one track per case; multiple concurrent tracks per person are out of scope | Team decision at M1 | Open |
| A-05 | Learning happens within working hours, as a share of weekly capacity | CONOPS §9 | Accepted |

## Issues

| ID | Issue | Action | Owner | Status |
|---|---|---|---|---|
| I-01 | Spike on branch `Krishna` uses `requirements.txt` and `python -m src.main`, while the repo is set up for `uv`, `just run` and `career_compass.cli` | Decide at M1 (WP-2.4); port into the `src/career_compass/` layout | Krishna | Open |
| I-02 | README on `main` documents modules that are not on `main` yet | Update README after the spike is merged or rewritten | Krishna | Open |
| I-03 | Spike has no ad hoc document ingestion (transcripts, KT docs, meeting notes), which the brief requires | WP-4.5 | Pritesh | Open |
| I-04 | CODEOWNERS and the required-approvals workflow name only Niraj and Krishna, so the other three can't approve PRs | Add `@priteshdurgapal`, `@MeganViga`, `@kunwarvishal18`; decide how many approvals a PR needs (suggest 2) | Niraj | Open |

## Dependencies

| ID | Dependency | Needed by | Owner | Status |
|---|---|---|---|---|
| D-01 | Frozen data contracts | WP-3 to WP-9 | Niraj | Due M1 |
| D-02 | Synthetic data with gold labels | WP-4, WP-5, WP-10 | Pritesh | Due before M2 |
| D-03 | Evaluator email list for Drive sharing | WP-12.3 | Niraj | Open |
| D-04 | Optional LLM API key (only if ADR-0009 LLM path is used) | WP-4.5 | Pritesh | Optional |
