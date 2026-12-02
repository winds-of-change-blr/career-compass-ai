# 02.2 Data Architecture

Maps to **brief Task 2** and the data half of Task 1. Rubric: "Data Pipeline and Quality Gates" (30%).

## 1. Principles

1. **Raw is sacred.** Bronze is append-only and never edited. Every downstream table can be rebuilt from Bronze plus versioned code.
2. **Contracts at every boundary.** Each entity has a versioned pydantic contract. Nothing enters Silver without passing it.
3. **Provenance on every fact.** Every Silver row and every extracted claim points back to its Bronze record and, for text, the character span.
4. **PII stops early.** Masking and pseudonymisation happen on the way into Silver. Analytical layers use pseudonymous keys.
5. **Point-in-time by default.** Every fact has `event_time` (when it was true) and `ingest_time` (when we learned it). Reads filter by `as_of`.

## 2. Source map

| # | Source (simulated system) | Category | Structure | Contents | Frequency / mode | Sensitivity | Tracks |
|---|---|---|---|---|---|---|---|
| S1 | ATS | Profile | Semi-structured (PDF/text resume, JSON) | Resume, interview feedback: positives and areas of improvement | Batch pre-joining; on-demand | High (personal, interview notes) | A |
| S2 | HRMS core | Profile | Structured | Employee master, role, grade, manager, location | Daily batch | Medium | A, B, C |
| S3 | JD and competency registry | Profile | Structured with text | JD with version, required skills and levels, competency matrix | On change | Low | A, B, C |
| S4 | Performance system | Profile | Semi-structured | Appraisals (ratings plus text), 360 and mentor feedback, delivery history | Quarterly batch; on nomination | High (committee inputs) | B |
| S5 | Week-1 check-in form | Profile | Unstructured text | Unsaid expectations from manager and buddy | On-demand, end of week 1 | Medium | A |
| S6 | Project / PoC tracker | Profile | Semi-structured | PoC or assignment brief, target platform, milestones, demo date | On-demand on tagging | Low to medium | C |
| S7 | LMS catalogue | Catalogue | Structured | Modules, hours, prerequisites, skills covered, versions | On change | Low | All |
| S8 | Rubric template library | Catalogue | Structured with text | Evaluation templates per track and module type | On change | Low | All |
| S9 | HRMS leave and shift feed | Schedule | Structured events | Approved leave, shift rota | Event stream (daily file in prototype) | High (leave reasons may be health) | All |
| S10 | Calendars, sprint and release plans | Schedule | Structured events | Release crunch, quarter-end, travel, PoC demo dates | Event stream | Medium | All |
| S11 | Ad hoc documents | Ad hoc | Unstructured | Meeting transcripts, KT documents, meeting notes | On-demand upload | Medium | A, C (and B as evidence) |

## 3. Ingestion design

### 3.1 Flows per category

```mermaid
flowchart LR
  subgraph Profiles
    S1 & S2 & S3 & S4 & S5 & S6
  end
  subgraph Catalogues
    S7 & S8
  end
  subgraph Schedule
    S9 & S10
  end
  subgraph Adhoc
    S11
  end
  Profiles -->|batch + on-demand| C1[Profile connector]
  Catalogues -->|on change| C2[Catalogue connector]
  Schedule -->|events| C3[Event connector]
  Adhoc -->|upload| C4[Document connector]
  C1 & C2 & C3 & C4 --> B[(Bronze)]
  B --> G{Gates G1 to G7}
  G -->|BLOCK| Q[(Quarantine)]
  G -->|pass| M[Mask and conform] --> SV[(Silver)]
  SV --> X[Chunk, embed] --> V[(Vector store)]
  SV --> CL[Claim extraction and reconciliation] --> SV
  SV --> W[(OLAP)]
  SV --> FS[Feature transforms] --> W & O[(OLTP online)]
```

| Category | Connector behaviour | Idempotency key |
|---|---|---|
| Profiles | Read case folder; detect file type; text extraction for resumes and notes | `sha256(source, file, content)` |
| Catalogues | Full snapshot per version; registry marks the active version | `catalogue_version` |
| Schedule events | Append to event log; validate contract; route to listener | `event_id` |
| Ad hoc documents | Store original; extract text; link to `case_id` and `doc_type` | `sha256(content)` |

### 3.2 Bronze record envelope

Every Bronze record is wrapped the same way, which gives provenance for free downstream:

```json
{
  "bronze_id": "brz_2026-12-04_S1_7f3a…",
  "source_system": "ATS",
  "source_ref": "data/synthetic/case_1/interview_feedback.json",
  "category": "PROFILE",
  "case_id": "CASE-001",
  "content_sha256": "7f3a…",
  "ingest_time": "2026-12-04T09:00:00Z",
  "ingest_run_id": "run-3f73a5db",
  "contract": "InterviewFeedback@1",
  "payload": { "…raw…": "…" }
}
```

### 3.3 Error handling, retries and audit

| Failure | Handling | Logged as |
|---|---|---|
| Transient I/O (file locked, network for LLM) | Retry with exponential backoff, 3 attempts, jitter | `INGEST_RETRY` then `INGEST_OK` or `INGEST_FAILED` |
| Unreadable file or parse error | No retry; record to Quarantine with `G1_PARSE` | `QUARANTINED` |
| Contract failure | Gate routing (see 03.1) | `GATE_RESULT` |
| Duplicate (same hash) | Skip, link to existing Bronze ID | `DUPLICATE_SKIPPED` |
| Whole source missing (for example no schedule feed) | Continue; G5 sets fallback capacity | `SOURCE_MISSING` |

Audit events are JSON lines: `{ts, run_id, stage, case_pseudo_id, action, source_ref, sha256, outcome, details}`.
No raw PII is ever written to the audit log.

## 4. Storage layers

| Layer | Purpose | Format and engine (prototype) | Key tables or collections | Access | Retention |
|---|---|---|---|---|---|
| **Bronze** | Raw, immutable landing zone | JSON envelopes on disk, partitioned `bronze/<source>/<ingest_date>/` | as received | Data steward only | Per DPDP retention class |
| **Quarantine** | Failed records awaiting remediation | JSON with gate results, `quarantine/<gate>/<date>/` | `quarantine_record` | Data steward only | Until resolved or 30 days |
| **Silver** | Cleansed, conformed, masked entities | Parquet, `silver/<entity>/` | `employee`, `role_jd`, `jd_skill`, `evidence`, `claim`, `module`, `rubric_template`, `schedule_event`, `document_chunk` | Pipeline service accounts | Rebuildable |
| **OLAP** | Analytics, offline features, metrics, history | DuckDB file `warehouse.duckdb` | `feat_offline` (point-in-time), `fact_plan_version`, `fact_gate_result`, `fact_drift_metric`, `dim_skill`, `dim_module` | L&D partner (pseudonymised) | Long term, aggregated |
| **Vector / document** | Semantic retrieval for JDs, rubrics, PoC guides, modules, ad hoc docs | LanceDB table on disk; TF-IDF fallback | `chunks(id, doc_type, version, case_id?, text, embedding, source_ref, span)` | Pipeline; RBAC on case docs | Versioned |
| **OLTP** | Low-latency operational state | SQLite `operational.db` | `plan`, `plan_version`, `plan_item`, `rubric`, `review`, `event_applied`, `feat_online` | Application roles via RBAC | Active plans plus history |

### 4.1 Core Silver data contracts (v1)

| Entity | Key fields | Notes |
|---|---|---|
| `Employee` | `employee_pseudo_id`, `role_id`, `grade`, `track`, `weekly_capacity_h`, `learning_bandwidth_h`, `event_time` | Names and emails removed; pseudonym is salted SHA-256 |
| `RoleJD` | `role_id`, `jd_version`, `effective_from`, `superseded_by?`, `required_skills[{skill_id, level, must_have}]` | Version registry drives G3 |
| `Evidence` | `evidence_id`, `employee_pseudo_id`, `kind` (resume, interview, appraisal, 360, delivery), `skill_id?`, `polarity` (strength, gap), `severity` (1 to 3), `rating?`, `event_time`, `source_bronze_id` | Structured view of profile signals |
| `Claim` | `claim_id`, `employee_pseudo_id`, `kind` (skill, responsibility), `text_norm`, `skill_id?`, `relation` (CONFIRMS, EXTENDS, CONFLICTS), `jd_ref`, `confidence`, `source_bronze_id`, `span[start,end]`, `extractor` (rule@v, llm@prompt_v) | From Week-1 notes, PoC briefs, ad hoc docs |
| `Module` | `module_id`, `skill_id`, `title`, `hours`, `prerequisites[]`, `level`, `catalogue_version` | |
| `RubricTemplate` | `template_id`, `track`, `module_type`, `criteria[{name, weight, descriptor}]`, `pass_threshold`, `reviewer_role`, `version` | |
| `ScheduleEvent` | `event_id`, `employee_pseudo_id`, `type` (LEAVE, WORK_CRUNCH, SHIFT, TRAVEL, DEADLINE_SHIFT, BANDWIDTH_CHANGE), `received_on`, `effective_from`, `effective_to?`, `hours_per_week?`, `new_deadline?`, `reason_category` | Free-text reason dropped; only a category kept (DPDP minimisation) |

Contracts live in `src/career_compass/contracts/` and are frozen at milestone M1. A change after M1
needs a version bump and a PR touching this table.

## 5. Unstructured inputs: parse, reconcile, store with provenance

Week-1 unsaid notes, PoC briefs and ad hoc documents go through the same four steps:

1. **Segment.** Split into sentences or bullet items; keep character offsets.
2. **Extract claims.** For each segment, extract `(kind, skill or responsibility, confidence)`:
   - *Rule extractor (default, deterministic):* skill dictionary and alias matching from the
     catalogue and JD vocabulary, plus responsibility patterns ("owns…", "expected to…", "on-call…").
   - *LLM extractor (optional, ADR-0009):* versioned prompt, JSON-schema output, cached by
     `sha256(prompt_version + text)`. Output that fails the schema falls back to the rule extractor.
3. **Reconcile** each claim against the formal source of truth for the track:
   - Onboarding and promotion: the target `RoleJD` at its active version.
   - Stack shift: the current assignment plus the PoC brief's target platform.

   | Relation | Rule | Effect downstream |
   |---|---|---|
   | `CONFIRMS` | Claim matches a JD skill or responsibility | Strengthens the evidence; no new gap |
   | `EXTENDS` | Claim is a real expectation not in the JD (unsaid) | Adds to the "unsaid responsibility delta" feature and may add modules |
   | `CONFLICTS` | Claim contradicts the JD or another source (for example the JD says no on-call, the note says on-call) | G4 raises a WARN; shown to the manager for resolution; not used for features until resolved |

4. **Store** in Silver `claim` with `source_bronze_id`, `span`, `extractor` and version, and index
   the segment in the vector store so a reviewer can jump to the original sentence.

Short-notice PoC briefs follow the same path through the on-demand mode so a plan can be drafted
within seconds of tagging.

## 6. Lineage

```mermaid
flowchart LR
  B[Bronze record<br/>sha256] --> S[Silver row<br/>contract@v]
  S --> C[Claim<br/>extractor@v, span]
  S & C --> F[Feature value<br/>feature@v, as_of]
  F --> P[Plan item<br/>planner@v, rules@v]
  P --> PV[Plan version<br/>event_id]
  PV --> R[Report]
```

Each arrow is written as a lineage event (`lineage.jsonl`, OpenLineage-style fields: run,
job, inputs, outputs), so any plan item can be walked back to its raw evidence. See
[05.1](../05-operations/01-versioning-orchestration-observability.md).
