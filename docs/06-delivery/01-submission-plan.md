# 06.1 Submission Plan

## 1. Bundle structure (prototype assets by pipeline stage)

```
Career-Compass-AI_<group>.zip   (8 MB or less)
  README.md                        # how to run, links to video and repo
  Career-Compass-AI-Report.pdf
  01_ingestion/                    # connector code excerpt or link, sample Bronze envelopes, audit.jsonl
  02_quality_gates/                # gate rules, quality_report.md, quarantine/ for Case 4
  03_feature_store/                # registry.yaml, sample offline and online rows, skew_report.md
  04_plan_and_rubrics/             # plans and rubrics for Cases 1 to 3
  05_schedule_engine/              # schedule_events.jsonl, before_after_*.md, diffs
  06_orchestration_versioning/     # manifest.json, pipeline.jsonl, lineage.jsonl, drift_report.md
  synthetic_data/                  # four cases and reference data
  source/                          # src/, tests/, pyproject.toml, uv.lock, justfile (no runtime DBs)
```

The demo video and anything over the limit go in a shared Drive folder. Give access to all
professors and learning facilitators for the course (emails from the announcement, RAID D-03),
and put the link on page 1 of the report and in `README.md`.

## 2. Report outline (PDF), mapped to the rubric

Target 20 to 25 pages plus appendix. Each section is assembled from the doc pack by the slice
owner named below; Niraj does one editing pass for consistent voice and figures.

| § | Section | Source docs | Rubric line | Writer |
|---|---|---|---|---|
| 0 | Title, team, links, executive summary (1 page) | Charter | All | Niraj |
| 1 | Problem framing and CONOPS: personas, journeys, human-AI posture, must-not-do, run modes, metrics | 01.1, 01.2 §6 | CONOPS 15% | Viganesh (metrics: Niraj) |
| 2 | Architecture: context, containers, run modes, sequences | 02.1 | Pipeline 30% | Niraj |
| 3 | Data ingestion and storage layers; unstructured reconciliation and provenance | 02.2 | Pipeline 30% | Pritesh |
| 4 | Data quality, quarantine, privacy, RBAC and DPDP | 03.1 | Pipeline 30% | Viganesh |
| 5 | Feature engineering and feature store: catalogue table, skew, leakage, fairness safeguards | 03.2 | Feature store 20% | Krishna |
| 6 | Plan, rubric and schedule engine; sample outputs before and after for three cases | 03.3, run outputs | Plan engine 20% | Krishna, Vishal |
| 7 | Versioning, orchestration, monitoring and drift; execution logs | 05.1, run outputs | Versioning 15% | Niraj |
| 8 | Tool choices and justification (ADR summary table), trade-offs | ADRs | Versioning 15% | Niraj (ADR owners supply rationale) |
| 9 | Testing and evaluation results | 04.1, eval report | All | Vishal |
| 10 | Responsible AI system card, limitations, future work | 03.5 | All | Krishna |
| A | Appendix: traceability matrix, data contracts, full gate catalogue | 01.3, 02.2 | All | Niraj |

## 3. Demo script (5 minutes or less)

Pre-run the batch before recording so the live part is fast. Show terminal plus rendered Markdown.
Vishal owns the script and the final edit. Each slice owner narrates their own segment (gates:
Viganesh, storage: Pritesh, features and plans: Krishna, live re-plan: Vishal, intro and
reproducibility: Niraj), recorded separately if needed and stitched together.

| Time | Scene | Shows | Rubric |
|---|---|---|---|
| 0:00 to 0:30 | Problem and architecture diagram | Three tracks, run modes, human approval | CONOPS |
| 0:30 to 0:40 | `just run batch --as-of 2026-11-30` already executed; show stage log summary | Orchestration | Versioning |
| 0:40 to 1:40 | Quality report: Cases 1 to 3 pass; Case 4 quarantined with every reason code; PII masked in Silver | Gates, quarantine, DPDP | Pipeline |
| 1:40 to 2:00 | Storage layers on disk: Bronze, Silver, DuckDB, vector index, SQLite; one claim with its source span | Storage, provenance | Pipeline |
| 2:00 to 2:45 | Feature table and registry; skew check output; fairness invariance test passing | Feature store, safeguards | Feature store |
| 2:45 to 3:30 | Plans and rubrics for Cases 1, 2, 3 with rationale | Plan engine | Plan engine |
| 3:30 to 4:20 | **Live:** drop a crunch event, `just run listen --watch`; show v1 → v2 diff; then Case 3 at risk and back on track | Event-driven re-plan | Plan engine |
| 4:20 to 4:50 | Manifest and rerun giving the same `run_id`; drift report | Reproducibility, drift | Versioning |
| 4:50 to 5:00 | Close: what is human-approved, limitations | CONOPS | CONOPS |

## 4. Pre-submission checklist

- [ ] `just check` green on a fresh clone; `just setup` and one run command work (NFR-06)
- [ ] All Must TCs pass; eval report targets met or explained
- [ ] Report covers every row of the traceability matrix; diagrams legible in PDF
- [ ] Demo video 5 minutes or less, text readable at 1080p
- [ ] Bundle 8 MB or less (TC-74); no DB files, model weights or `.env`
- [ ] Drive folder shared with every evaluator; link tested in a private window
- [ ] PII scan of bundle clean (TC-55)
- [ ] Tag `v1.0.0` on `main`; all five members sign off
