# 01.1 Concept of Operations (CONOPS)

Structure follows IEEE 1362 (CONOPS), adapted for an AI-assisted system. This document maps to
**brief Task 1** and to the rubric line "Problem Formulation and CONOPS" (15%).

## Operational view

How the system is operated, seen from the people who use it. Read top to bottom: each **stage**
is a box and each numbered **step** inside it is what happens. Blue is the employee, green is
the AI drafting, red is a record that's held back, and amber nodes marked **H** are the points
where a named person decides. The AI never moves past an amber node on its own.

**Figure 1. Stages of operation, all three tracks**

```mermaid
flowchart TB
  subgraph S1["STAGE 1 · An employee enters a track"]
    A1["<b>Track A · New hire</b><br/>Offer accepted (batch)<br/>Week-1 check-in (on demand)"]
    B1["<b>Track B · Promotion candidate</b><br/>Quarterly sweep (batch)<br/>Nomination (on demand)"]
    C1["<b>Track C · PoC or assignment engineer</b><br/>Tagged with brief and demo date<br/>(on demand)"]
  end

  subgraph S2["STAGE 2 · AI gathers and checks the evidence"]
    G1["<b>2.1</b> Collect resume, interview notes, JD, appraisals, 360,<br/>Week-1 notes, PoC brief, KT docs, leave and calendars<br/><b>2.2</b> Mask personal data"]
    G2{{"<b>2.3</b> Complete, current,<br/>consistent, no exposed PII?"}}
  end

  subgraph S3["STAGE 3 · AI finds the real gaps"]
    F1["<b>3.1</b> Compare evidence with the target role or platform<br/><b>3.2</b> Add unsaid duties from Week-1 notes, briefs, transcripts<br/><b>3.3</b> Score each gap and keep its source<br/><i>Leave, shifts and workload never change these scores</i>"]
  end

  subgraph S4["STAGE 4 · AI drafts the plan and how it will be judged"]
    P1["<b>4.1</b> Pick modules for the gaps, prerequisites first<br/><b>4.2</b> Fit dates to the person's real weekly hours<br/><b>4.3</b> Attach task or demo, rubric, pass mark, reviewer<br/><b>4.4</b> Save as <b>DRAFT</b> with a reason per module"]
  end

  subgraph S5["STAGE 5 · Manager reviews and decides"]
    M{{"<b>H</b> · Manager reviews:<br/>approve, edit or<br/>send back"}}
  end

  subgraph S6["STAGE 6 · Employee learns and is evaluated"]
    E1["<b>6.1</b> Employee sees own plan and rubric<br/><b>6.2</b> Learns, then submits the task or PoC demo<br/><i>Schedule changes re-plan dates here (Figure 2)</i>"]
    E3{{"<b>H</b> · SME scores against<br/>the rubric, manager<br/>signs off"}}
  end

  subgraph S7["STAGE 7 · Learn from outcomes"]
    O1["Skill lift, plan relevance, reviewer edits and drift go to L&D metrics<br/><i>Outcomes are never used as inputs to score people</i>"]
  end

  Q["<b>Held back</b> in quarantine with reasons.<br/>No plan is made.<br/><b>H</b> · Data steward fixes the source and resubmits"]
  LD(["<b>H</b> · L&D partner keeps modules<br/>and rubric templates current"])
  PP(["<b>H</b> · Promotion panel reads the<br/>evidence pack and decides<br/>outside the system (Track B)"])

  C1 & B1 & A1 --> G1 --> G2
  G2 -- yes --> F1 --> P1 --> M
  G2 -- no --> Q
  LD -. catalogue .-> P1
  F1 -. evidence pack .-> PP
  M -- approved --> E1 --> E3
  E3 -- passed --> O1

  classDef emp fill:#eef0fb,stroke:#3730a3,color:#1e1b4b
  classDef ai fill:#e6f4f1,stroke:#0f766e,color:#134e4a
  classDef human fill:#fdf3e3,stroke:#b45309,color:#78350f
  classDef hold fill:#fdecec,stroke:#b91c1c,color:#7f1d1d
  class A1,B1,C1,E1 emp
  class G1,G2,F1,P1,O1 ai
  class M,PP,LD,E3 human
  class Q hold
  style S1 fill:#f8fafc,stroke:#94a3b8
  style S2 fill:#f8fafc,stroke:#94a3b8
  style S3 fill:#f8fafc,stroke:#94a3b8
  style S4 fill:#f8fafc,stroke:#94a3b8
  style S5 fill:#f8fafc,stroke:#94a3b8
  style S6 fill:#f8fafc,stroke:#94a3b8
  style S7 fill:#f8fafc,stroke:#94a3b8
```

**Figure 2. Schedule change during Stage 6 (event-driven re-plan)**

```mermaid
flowchart LR
  EV["<b>6a.1</b> Something changes<br/>Employee: leave, travel<br/>Manager: release crunch, quarter-end,<br/>shift duty, PoC deadline move"]
  R1["<b>6a.2</b> AI makes a new plan version<br/>Dates and checkpoints move<br/>Modules, order and pass marks stay the same<br/>Before-and-after diff recorded"]
  R2{{"<b>6a.3</b> Hard deadline<br/>now missed?"}}
  N["<b>6a.4</b> Employee and manager<br/>get the new dates"]
  R3["<b>6a.5</b> Flag at risk and suggest options:<br/>must-have modules only, more hours,<br/>or move the deadline"]
  M{{"<b>H</b> · Manager chooses<br/>an option"}}
  EV --> R1 --> R2
  R2 -- no --> N
  R2 -- yes --> R3 --> M
  M -- choice recorded as a new event --> R1
  classDef emp fill:#eef0fb,stroke:#3730a3,color:#1e1b4b
  classDef ai fill:#e6f4f1,stroke:#0f766e,color:#134e4a
  classDef human fill:#fdf3e3,stroke:#b45309,color:#78350f
  class EV,N emp
  class R1,R2,R3 ai
  class M human
```

| Stage | Who acts | Run mode |
|---|---|---|
| 1. Enter a track | Employee, triggered by HR, manager or the promotion calendar | Batch or on demand |
| 2. Gather and check evidence | AI, with the data steward for held-back records | Same as stage 1 |
| 3. Find the gaps | AI | Same as stage 1 |
| 4. Draft plan and evaluation | AI, from the catalogue the L&D partner maintains | Same as stage 1 |
| 5. Review and decide | Manager; promotion panel for Track B | Human |
| 6. Learn and be evaluated | Employee, then SME and manager | Human, with event-driven re-plans (Figure 2) |
| 7. Learn from outcomes | L&D partner | Batch |

*For the PDF report, use the exported images
[`img/conops-stages.png`](img/conops-stages.png) and
[`img/conops-schedule-change.png`](img/conops-schedule-change.png). The Mermaid sources are in
`img/*.mmd`; re-export the images after editing the diagrams above.*

## 1. Problem framing

| Today (as-is) | Target (to-be) |
|---|---|
| Static, generic catalogue assigned by job title | Personalised plan built from the person's evidence and the role's real demands |
| Week-1 "unsaid" expectations live in people's heads | Unsaid expectations captured, reconciled against the JD and planned for |
| Evaluation is ad hoc, often "attended the course" | Each module has a practical task, rubric, threshold and named reviewer |
| A release crunch or leave silently breaks the plan | Schedule events re-plan automatically, with a versioned, explainable diff |
| No audit trail of why someone was recommended training | Every recommendation traces to evidence, feature values and versions |

**AI framing.** This is a decision-support system, not a decision-making system. The AI tasks are:
information extraction (claims from resumes, notes and briefs), similarity and retrieval (skills
to JD and modules), gap scoring, constrained planning (topological ordering under capacity), and
re-planning. No task predicts or decides an employment outcome.

## 2. System boundary (technical view)

```mermaid
flowchart LR
  subgraph External sources
    HR[HRMS: profiles, leave, shifts]
    ATS[ATS: resumes, interview feedback]
    PERF[Performance: appraisals, 360]
    LMS[LMS: modules, rubrics]
    CAL[Calendars, sprint and PoC trackers]
    DOCS[Ad hoc docs: transcripts, KT, notes]
  end
  subgraph CC[Career Compass AI - system boundary]
    ING[Ingestion] --> QG[Quality gates] --> FS[Feature store] --> GEN[Plan and rubric generator] --> SCH[Schedule engine]
    EVT[Event listener] --> SCH
  end
  HR & ATS & PERF & LMS & DOCS --> ING
  CAL --> EVT
  SCH --> OUT[Draft plans, rubrics, diffs]
  OUT --> REV[Human reviewers approve or edit]
```

Inside the boundary: ingestion, validation, storage, features, generation, scheduling,
versioning, monitoring. Outside: source systems (simulated with synthetic files), the LMS that
delivers training, and the human approval itself (we record it, we do not perform it).

## 3. Personas

| Persona | Goals | Pain points | What they do in the system | Sees |
|---|---|---|---|---|
| **Employee** (new joiner, promotion candidate, PoC engineer) | Know what to learn, in what order, by when, and how they will be assessed | Generic courses, unclear bar, plans that ignore their workload | Views own plan and rubric, raises a schedule change (leave, travel) | Own plan, rubric, own feedback summary (not raw interview or committee notes) |
| **Reporting, hiring or PoC manager** | Get the person productive or ready on time | No time to build plans, surprises at deadlines | Reviews and approves the draft plan, raises crunch or deadline events, signs off evaluations | Team plans, at-risk flags, summarised gaps |
| **L&D partner** | Relevant catalogue, measurable impact, compliance | Can't show training ROI, catalogue drift | Curates modules and rubric templates, monitors metrics and drift | Aggregates, catalogue, pseudonymised analytics |
| **SME assessor** | Fair, clear, consistent evaluation | Vague criteria | Reviews rubric, scores the practical task, signs off | Assigned module rubric and submissions only |
| **Promotion panel** (secondary) | Evidence-based readiness view | Inconsistent evidence | Reads readiness gap and evidence; decides outside the system | Promotion case pack |
| **Platform admin / data steward** (secondary) | Healthy pipeline, compliant data | Bad data, PII leaks | Reviews quarantine, runs reprocessing, handles erasure | Quarantine, logs, no business content beyond need |

## 4. Operational scenarios (journeys)

### 4.1 Track A: New-hire onboarding

1. **Pre-joining (batch).** Offer accepted. Resume, interview feedback and JD (versioned) are
   ingested in the nightly batch. A provisional plan is drafted from JD gaps and interview areas of improvement.
2. **Week 1 (on-demand).** The manager logs a Week-1 check-in with unsaid expectations ("owns the
   nightly reconciliation handoff", "on-call after month two"). The system extracts claims,
   reconciles them against the JD (`EXTENDS`), and re-drafts the plan with new modules.
3. **Review.** Manager approves or edits. L&D partner checks the rubric.
4. **Disruption (event-driven).** A two-week release crunch drops bandwidth from 6 to 1.5 hours a week. Dates shift; a diff is recorded and the manager is notified.
5. **Evaluation.** SME scores the practical task against the rubric; manager signs off.

### 4.2 Track B: Internal promotion and role growth

1. **Promotion sweep (batch, quarterly)** or **nomination (on-demand).** Current and target JD with
   competency matrix, past appraisals, delivery history and 360 or mentor feedback are ingested.
2. The system computes a readiness gap per competency and drafts a development plan with
   higher-bar rubrics (design review, presentation).
3. The panel sees the evidence and gap. **The system never states "promote" or "not ready".**
4. **Disruption.** Approved leave over the holidays: dates shift, content and rubric do not.

### 4.3 Track C: Work-stack, assignment or PoC shift

1. **PoC tagging (on-demand).** The employee is tagged to a PoC on a new platform with a brief and
   a hard demo date. The brief and any KT documents or meeting notes are ingested.
2. The system computes the stack delta (current vs target platform) and ramp-up urgency, and drafts
   a compressed plan of must-have modules only, with a PoC demo as the evaluation.
3. **Disruption.** Bandwidth drops for demo prep, then the client moves the demo date. Each event
   produces a new version; the at-risk flag turns on and off with the reason.

## 5. Human-AI interaction posture

| AI does | Human does |
|---|---|
| Extracts claims, scores gaps, retrieves modules, drafts plans and rubrics | Reviews, edits and approves the plan |
| Recalculates dates on schedule events and explains the diff | Accepts the new timeline, or chooses a mitigation when at risk |
| Flags conflicts, stale versions, missing feeds, PII | Resolves quarantined records |
| Proposes mitigations (reduce to must-have modules, request bandwidth) | Decides whether to apply them |
| Records evidence for the promotion panel | Makes the promotion decision outside the system |

Every AI output has status `DRAFT_PENDING_REVIEW` until a named human approves it. Approval,
edits and rejections are logged and are the feedback signal for continual learning.

## 6. Must-not-do boundaries

| ID | The system must not | Enforced by |
|---|---|---|
| MND-01 | Auto-approve or recommend for or against a promotion | No such output type exists; AIR-04; test TC-50 |
| MND-02 | Pass or fail probation, or make any employment decision | Same as above |
| MND-03 | Use leave, health, shift pattern or caregiving status to score ability or select content | AIR-03, feature lineage check, invariance test |
| MND-04 | Use future information (post-training scores, outcomes) as features | AIR-02, G7 gate, point-in-time reads |
| MND-05 | Show raw interview notes, committee inputs or calendar details to unauthorised roles | FR-23, RBAC tests |
| MND-06 | Store or propagate unmasked PII beyond Bronze and Quarantine | FR-20, NFR-04 |
| MND-07 | Silently drop a record | Quarantine with reason code, audit log |
| MND-08 | Let an LLM output reach a plan without schema validation and a deterministic fallback | AIR-05 |

## 7. Run modes

| Mode | Trigger | Scope | Example | Latency expectation |
|---|---|---|---|---|
| **Batch** | Schedule (nightly, quarterly) | Many cases | Pre-joining preparation, promotion sweep, catalogue refresh, drift report | Minutes |
| **On-demand** | User action or API call | One case | Week-1 check-in, promotion nomination, PoC tagging | Seconds |
| **Event-driven** | Schedule event arrives | Affected cases | Crunch, leave, deadline shift, bandwidth change | Under 2 s p95 per case |

## 8. Success metrics

| Layer | Metric | Why it matters | Target |
|---|---|---|---|
| Business | Plan relevance (modules mapped to real gaps) | Avoid generic training | at least 0.8 |
| Business | Rubric clarity (completeness and SME rating) | Objective evaluation | 100% complete; 4 of 5 |
| Business | Skill lift after training | Training works | +20 points (pilot) |
| Business | Time to productivity (onboarding), on-time PoC readiness (stack shift) | Business value | -20% / at least 90% on time |
| ML / AI | Gap recall and precision against gold labels | Generator quality | at least 0.9 / at least 0.8 |
| ML / AI | Unsaid-expectation extraction accuracy | Captures the hidden job | at least 0.8 F1 on labelled notes |
| ML / AI | Prerequisite violations | Plans are valid | 0 |
| Responsible AI | Fairness parity across shifts and leave | No penalty for leave or rotational shifts | 0 score difference |
| NFR | Schedule-update latency | Responsive | p95 under 2 s |
| NFR | Auditability, reproducibility | Trust, compliance | 100% |
| Data | Quarantine precision and recall | Bad data never reaches plans | 100% on labelled set |

## 9. Operational constraints

- Learning happens inside working hours. Bandwidth is a share of capacity and is never above it.
- Plans start on the Monday after the as-of date, and schedule changes take effect from the Monday after receipt (configurable).
- Mandatory compliance modules are out of scope for personalisation.
- India DPDP Act 2023 applies: purpose limitation, data minimisation, consent or legitimate use, erasure, breach reporting.
- The prototype runs offline on a laptop with synthetic data only.
