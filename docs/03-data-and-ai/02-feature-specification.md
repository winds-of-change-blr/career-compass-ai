# 03.2 Feature Specification and Feature Store Design

Maps to **brief Task 4**. Rubric: "Feature Store and Skew/Leakage Prevention" (20%).
This document is also the "feature metadata documentation" deliverable for the report.

## 1. Entities and keys

| Entity | Key | Notes |
|---|---|---|
| `case` | `employee_pseudo_id`, `track` | One plan per case |
| `case_skill` | `employee_pseudo_id`, `track`, `skill_id` | Per required skill of the target |
| `case_week` | `employee_pseudo_id`, `week_start` | For capacity features |

Every feature row also carries `as_of`, `feature_version`, `computed_in_run`.

## 2. Feature groups

Two groups are kept strictly apart. This is the core fairness safeguard.

| Group | Consumers | May read | Must never read |
|---|---|---|---|
| **G-FIT** Fitment and gap | Module selector, rubric depth, readiness view | Silver `evidence`, `claim`, `role_jd`, `employee` (skills, role) | Leave, shifts, crunch, health, outcomes |
| **G-CAP** Schedule and capacity | Scheduler only | Silver `schedule_event`, `employee` (capacity, bandwidth), `module` (hours, prereqs) | Evidence, ratings, outcomes |

The registry enforces this with an `allowed_sources` list per feature; a test fails if a G-FIT
transform touches a G-CAP source (lineage check, TC-26).

## 3. Feature catalogue

Notation: `R` = required skills of the target JD with weights `w_s` (must-have 2, nice-to-have 1);
`level_req(s)`, `level_have(s)` on a 0 to 3 scale; evidence restricted to `event_time <= as_of`.

### 3.1 G-FIT: fitment and gap

| Feature | Entity | Track | Source | Formula | Range | Safeguards |
|---|---|---|---|---|---|---|
| `skill_gap` | case_skill | all | role_jd, evidence, claim | `max(0, level_req(s) - level_have(s)) / 3` where `level_have` is the max of resume evidence, confirmed claims and appraisal level for `s` | 0 to 1 | PIT read; conflicting evidence excluded (G4) |
| `jd_match_score` | case | A, B | role_jd, evidence | `Σ w_s · (1 - skill_gap_s) / Σ w_s` | 0 to 1 | PIT read |
| `interview_strength` | case | A | evidence (interview) | `(positives - gaps) / (positives + gaps)`, rescaled to 0 to 1 | 0 to 1 | Text masked; counts only |
| `improvement_severity` | case_skill | A, B | evidence (interview gaps, appraisal improvements) | max severity (1 low to 3 high) of gap mentions mapped to `s`, normalised | 0 to 1 | PIT read |
| `appraisal_strength` | case | B | evidence (appraisal) | mean of last 3 appraisal ratings normalised to 0 to 1, recency-weighted (0.5, 0.3, 0.2) | 0 to 1 | Only appraisals with `event_time <= as_of`; never the current cycle's committee result |
| `feedback_360_alignment` | case | B | evidence (360) | `1 - |mean_360 - mean_appraisal| / 4` | 0 to 1 | Low value feeds G4 WARN, not penalties |
| `unsaid_resp_delta` | case | A, C | claim | count of `EXTENDS` claims not covered by any JD responsibility; plus list of skills implied | count, list | Source span kept for review |
| `promotion_readiness_gap` | case | B | role_jd (target competency matrix), evidence | `Σ w_c · max(0, level_target(c) - level_current(c)) / Σ w_c · 3` over competencies | 0 to 1 | Never outputs a "ready" label; gap per competency only |
| `stack_delta` | case | C | employee (current stack), claim (brief), role_jd (assignment) | `|target_stack \ current_stack| / |target_stack|` with adjacency credit (0.5 if a related skill is known, for example Express given Node.js) | 0 to 1 | PIT read |
| `ramp_urgency` | case | C | brief (deadline) and capacity | `clip(required_hours / (weeks_to_deadline · bandwidth), 0, 2) / 2` | 0 to 1 | Uses planned bandwidth from the brief date, not later events, so it is stable for selection |

Note on `ramp_urgency`: it uses deadline and hours, which is legitimate for the PoC track
(the brief requires urgency). It never uses leave or shift data; capacity changes later affect only the schedule.

### 3.2 G-CAP: schedule and capacity

| Feature | Entity | Source | Formula | Safeguards |
|---|---|---|---|---|
| `weekly_available_hours` | case_week | employee, schedule_event | baseline bandwidth, overridden by the latest event effective in that week (leave → 0, crunch → event hours, bandwidth change → new hours), capped by capacity | Event `received_on <= as_of` only |
| `high_load_windows` | case | schedule_event | list of `[start, end, type]` for crunch, quarter-end, travel, PoC demo | Reason category only |
| `module_prereq_depth` | module | module | longest path from a root in the prerequisite DAG | Catalogue version pinned |
| `capacity_assumed` | case | G5 | true if fallback bandwidth was used | Shown on plan |

## 4. Feature store design

```mermaid
flowchart LR
  REG[registry.yaml<br/>name, version, group, entity,<br/>allowed_sources, formula, owner,<br/>freshness, safeguards] -.validates.-> TX
  SV[(Silver)] -->|point-in-time read at as_of| TX[One transform function per group]
  TX --> OFF[(Offline: DuckDB feat_offline<br/>append, keyed by entity + as_of)]
  TX --> ON[(Online: SQLite feat_online<br/>latest per entity)]
  OFF & ON --> SK{Skew check}
  SK -->|mismatch| FAIL[Fail run for that case]
  ON --> GEN[Generator and scheduler]
  OFF --> BT[Backtests, analytics, drift]
```

Registry entry example:

```yaml
- name: stack_delta
  version: 1
  group: G-FIT
  entity: case
  tracks: [STACK_SHIFT]
  allowed_sources: [silver.employee.current_stack, silver.claim, silver.role_jd]
  formula: "|target \\ current| / |target| with adjacency credit 0.5"
  dtype: float
  range: [0, 1]
  freshness: on_demand
  owner: krishna
  safeguards: [point_in_time, no_capacity_inputs]
```

APIs: `materialise(as_of, cases)`, `get_online(case)`, `get_offline(case, as_of)`. Both views are
written from the **same in-memory result** of one call, which is what makes skew structurally
impossible; the skew check proves it on every run.

## 5. Safeguards

### 5.1 Training-serving skew (AIR-01)

| Risk | Safeguard | Test |
|---|---|---|
| Different code offline vs online | Single transform library; no feature logic in the generator | TC-23: generator imports no transform code except via the store API |
| Values diverge between stores | Skew check: for each case, `|offline - online| < 1e-9` for numeric features, equality for lists | TC-24: run fails on an injected mismatch |
| Version mismatch | Rows carry `feature_version`; generator refuses rows from a different version than the registry | TC-28 |

### 5.2 Leakage (AIR-02)

| Risk | Safeguard | Test |
|---|---|---|
| Future outcomes as inputs (post-training score, promotion or PoC outcome, probation result) | G7 strips fields; registry `allowed_sources` excludes outcome tables; skill lift is computed only in monitoring, after plans | TC-25 |
| Future evidence (appraisal after `as_of`, late events) | Point-in-time read: `event_time <= as_of` and `ingest_time <= as_of` | TC-25 (backtest at an earlier `as_of` gives the earlier values) |
| Target leakage in backtests | Offline table is append-only by `as_of`; backtests join on `as_of`, never latest | TC-28 |

### 5.3 Fairness (AIR-03)

| Risk | Safeguard | Test |
|---|---|---|
| Penalising leave or rotational shifts | G-FIT cannot read G-CAP sources (lineage check); schedule events change dates only | TC-26 lineage, TC-27 invariance |
| Lower rubric bar or fewer modules for people on leave | Rubric threshold depends on track policy only; module set fixed by G-FIT | TC-27: add leave and shift events to a case, assert identical G-FIT values, module set and thresholds |
| Proxy bias via text (gendered words, health) | Masking; health terms quarantined; features are counts and levels, not raw text | TC-15 |
| Group disparity | Monitoring reports gap-score parity across shift pattern and leave-taken groups on the synthetic population | TC-66 |
