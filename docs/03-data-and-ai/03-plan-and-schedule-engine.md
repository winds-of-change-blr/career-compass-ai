# 03.3 Plan, Rubric and Schedule Engine Design

Maps to **brief Task 5**. Rubric: "Plan, Evaluation and Schedule Engine" (20%).

## 1. Track policies

Track behaviour is configuration (`config/track_policies.yaml`, versioned as `planner-x.y`).

| Policy | Onboarding (A) | Promotion (B) | Stack shift / PoC (C) |
|---|---|---|---|
| Gap threshold to include a skill | `skill_gap >= 0.34` (one level) | `>= 0.34` on target competencies | `>= 0.34`, must-have only |
| Extra inputs | Unsaid `EXTENDS` claims | Promotion readiness gap per competency | Stack delta, ramp urgency |
| Ordering tiebreak | Severity, then prereq depth | Competency weight, then depth | Must-have for demo first, then depth |
| Hours multiplier | 1.0 | 1.0 | 0.75 (focused, task-oriented) |
| Evaluation style | Hands-on lab in team context | Design review and presentation | PoC demo against the brief |
| Pass threshold | 70% | 80% | 70% and demo accepted |
| Reviewer | Hiring manager plus module SME | Promotion panel SME plus mentor | PoC manager plus platform SME |
| Hard deadline | Probation milestone (soft) | None (soft target) | PoC demo date (hard) |

## 2. Plan generation algorithm

```
generate(case, as_of):
  f      = feature_store.get_online(case)                  # G-FIT only
  gaps   = [s for s in target skills if f.skill_gap[s] >= policy.gap_threshold]
  gaps  += skills implied by EXTENDS claims (unsaid delta)
  cands  = exact_map(gaps → modules)                       # skill_id → module_id via catalogue
  cands += retrieve(vector_store, gap text, k=3) for unmapped gaps    # fallback, logged
  mods   = prerequisite_closure(cands, catalogue)          # add missing prereqs not already mastered
  order  = topological_sort(mods, key=policy.tiebreak)     # Kahn's algorithm, deterministic tiebreak
  if cycle: raise CatalogueError → case marked FAILED_GENERATION (not quarantined data)
  items  = [PlanItem(module, hours·policy.multiplier, rubric(module, track), rationale(...))]
  timeline = scheduler.schedule(items, capacity features, start = next Monday after as_of)
  return Plan(version=1, status=DRAFT_PENDING_REVIEW, items, timeline, versions, input_hashes)
```

Properties we test: every prerequisite appears earlier than its dependant (TC-31); mastered skills
are not re-taught (TC-32); same inputs give the same plan bytes (TC-33, NFR-01).

### 2.1 Rationale per item (FR-30)

```json
{
  "module_id": "MOD-K8S",
  "why": "Gap in Kubernetes (required level 2, evidence level 0)",
  "evidence": [
    {"source": "interview_feedback", "bronze_id": "brz_…", "quote_masked": "Missing containerization knowledge"},
    {"source": "week1_note", "claim_id": "clm_…", "relation": "EXTENDS", "span": [14, 52]}
  ],
  "features": {"skill_gap": 0.67, "improvement_severity": 0.67},
  "added_as_prerequisite_of": null,
  "selected_by": "exact_map"
}
```

## 3. Evaluation criteria and rubric mapping

Each plan item gets a rubric built from the track's template plus the module's evaluation task.

| Field | Source |
|---|---|
| `deliverable` | Module `evaluation_task` (for example "Deploy a service on a cluster with probes and autoscaling"); for PoC track, a slice of the PoC demo |
| `criteria[]` | Template criteria with weights, for example Functional correctness 40%, Engineering quality 25%, Operational readiness 20%, Explanation 15% |
| `descriptors` | Per criterion: what 1 (below), 2 (meets) and 3 (exceeds) look like |
| `pass_threshold` | Track policy (70% or 80%) |
| `reviewer_role` and `reviewer_group` | Track policy plus module SME group |
| `checkpoint_date` | Module end (Friday) plus evaluation lag (5 working days by default) |
| `status` | `DRAFT_PENDING_REVIEW` → `APPROVED` by L&D partner or manager |

Rubric completeness (every field present) is test TC-34; threshold depends only on track (TC-35, fairness).

## 4. Schedule engine and event-driven recalculation

### 4.1 Scheduling model

- Time unit: week starting Monday. Each week has `weekly_available_hours` from G-CAP.
- Modules are placed in topological order; a module may span weeks; a module starts only after all
  its prerequisites' end weeks (strict, no overlap with prerequisites). Independent modules may overlap
  only if the policy allows parallelism (off by default for clarity).
- Leave week: 0 hours, so nothing progresses. Crunch: reduced hours.
- Checkpoint = module end plus evaluation lag; checkpoints in a zero-hour week move to the next working week.
- Guard: if a plan cannot finish within 104 weeks, fail with `UNSCHEDULABLE`.

### 4.2 Event semantics

| Event type | Effect on capacity | Effect on deadline | Never changes |
|---|---|---|---|
| `LEAVE` | 0 h/week in window | none | Module set, order, rubric |
| `WORK_CRUNCH` (release, quarter-end, audit) | `hours_per_week` in window | none | Same |
| `SHIFT` (rotational duty) | reduced hours per rota | none | Same |
| `TRAVEL` | reduced hours in window | none | Same |
| `BANDWIDTH_CHANGE` | new baseline from `effective_from` | none | Same |
| `DEADLINE_SHIFT` | none | new deadline | Same |

Effective date: the Monday on or after `max(effective_from, received_on)`. Completed work before
that date is frozen; only the remaining hours are re-placed.

### 4.3 Recalculation flow

```mermaid
stateDiagram-v2
  [*] --> Received
  Received --> Rejected: E1 gate fails
  Received --> Ignored: event_id already applied
  Received --> Replanning: valid and new
  Replanning --> NewVersion: shift dates and checkpoints, keep order
  NewVersion --> AtRisk: finish after hard deadline
  NewVersion --> OnTrack
  AtRisk --> PendingManager: propose mitigations
  OnTrack --> [*]
  PendingManager --> [*]
```

### 4.4 Versioned timeline diff (FR-32)

Stored in OLTP `plan_version` and rendered to Markdown:

| Module | Prereqs | v1 start → end | v2 start → end | Shift (days) | Checkpoint v1 → v2 | Reviewer |
|---|---|---|---|---|---|---|
| Containers with Docker | none | 2026-12-28 → 2027-01-08 | 2027-01-11 → 2027-01-22 | +14 | 2027-01-15 → 2027-01-29 | Hiring manager + Platform SME |

Diff header: `case, from_version, to_version, event_id, event_type, window, hours before → after,
finish shift, at_risk before → after, rules and planner versions`.

Rollback (FR-33): `rollback --case X --to v1` re-activates v1 and records a `ROLLBACK` entry as
version n+1, so history is never rewritten.

### 4.5 At-risk handling (FR-34)

When projected finish passes a hard deadline, the engine proposes, but does not apply:
(1) keep only must-have modules for the deadline and defer the rest, (2) request extra bandwidth of
X h/week for N weeks, (3) move the deadline. The manager chooses; the choice is recorded as an event.

## 5. Sample outputs required (FR-35)

For each of Cases 1 to 3, the run produces `before_after_<case>.md` with: plan v1 table, the event,
plan v2 (and v3 for Case 3) table, the diff, at-risk transitions, and the rubric per module.
Case 4 produces a quarantine report instead. Planned disruptions:

| Case | Event | Expected effect |
|---|---|---|
| 1 Onboarding | 2-week release crunch, 6 → 1.5 h/week | Later modules shift about +2 weeks; content unchanged |
| 2 Promotion | Approved leave over the holidays | Dates shift by leave length; rubric bar unchanged (fairness) |
| 3 PoC | Bandwidth cut for demo prep, then the client moves the demo date | v2 at risk with mitigation proposals; v3 back on track |
