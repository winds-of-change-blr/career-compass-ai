# 03.1 Data Quality and Governance (DPDP)

Maps to **brief Task 3**. Rubric: "Data Pipeline and Quality Gates" (30%).

## 1. Where the gates sit

Gates run between Bronze and Silver, so nothing unvalidated can reach features, plans or metrics.
A second, smaller gate runs on every incoming schedule event before the listener applies it.

## 2. Gate catalogue

Rules are pure functions configured in `config/gates.yaml` (versioned as `gates-x.y`, recorded in the manifest).

| Gate | Checks | Example failure | Severity | Routing |
|---|---|---|---|---|
| **G1 Schema** | Record parses; matches its contract: types, enums, ranges (`0 <= bandwidth <= capacity <= 60`) | `track: "PROMO"` not in enum; hours as string | BLOCK | Quarantine `G1_SCHEMA` |
| **G2 Completeness** | Mandatory fields per track: A needs resume or profile, JD id and version, interview feedback; B needs current and target JD, at least one appraisal; C needs current stack, brief, target platform, deadline | Case 4: JD version missing | BLOCK | Quarantine `G2_MISSING_<field>` |
| **G3 Freshness and version** | JD or rubric version is active in the registry; record not older than `max_record_age_days` | JD v1 superseded by v2 | FALLBACK if a newer version exists (re-map to active, flag); BLOCK if unknown | Silver with `STALE_VERSION_REMAPPED`, or Quarantine |
| **G4 Consistency** | Same skill as strength and gap; appraisal vs 360 rating gap at least 2 points; bandwidth above capacity; deadline before start; claim `CONFLICTS` with JD | Case 4: "strong Spark" and "no Spark experience" | WARN for soft conflicts (shown to reviewer, conflicting evidence excluded from features); BLOCK for impossible values | Silver with conflict flags, or Quarantine |
| **G5 Schedule feed** | Schedule feed present and fresh for the case | No leave or shift feed for the case | FALLBACK | Default bandwidth (4 h/week), plan flagged `ASSUMED_CAPACITY` |
| **G6 PII** | Detect names, emails, phones, Aadhaar, PAN, health terms in structured and free text | Case 4: Aadhaar in interview text; phone field | Structured: mask or drop and continue (WARN). High-risk identifiers in free text: BLOCK | Quarantine `G6_PII_FREE_TEXT` |
| **G7 Leakage fields** | Outcome fields present (`post_training_score`, `promotion_outcome`, `poc_outcome`, `probation_result`) | Case 4: `postTrainingScore: 92` | WARN, strip field before Silver, log `LEAKAGE_FIELD_STRIPPED` | Silver without the field |
| **E1 Event gate** | Event contract; `effective_from >= received_on`; known case; idempotency | Event for unknown case | BLOCK | Event quarantine |

## 3. Quarantine and fallback routing

```mermaid
flowchart LR
  R[Bronze record] --> G1 --> G2 --> G3 --> G4 --> G5 --> G6 --> G7
  G1 & G2 -->|fail| Q[(Quarantine)]
  G3 -->|unknown version| Q
  G3 -->|superseded| F1[Remap to active version + flag]
  G4 -->|impossible| Q
  G4 -->|soft conflict| W1[Flag, exclude conflicting evidence]
  G5 -->|missing feed| F2[Default capacity + ASSUMED_CAPACITY]
  G6 -->|free-text high-risk PII| Q
  G6 -->|structured PII| M[Mask or drop]
  G7 -->|outcome field| S1[Strip + log]
  F1 & W1 & F2 & M & S1 --> SV[(Silver)]
```

Rules:

- **All gates run** even after a BLOCK, so the quarantine record lists every problem at once (better remediation).
- A quarantine record holds: `bronze_id`, gate results `[{gate, code, severity, message, field, remediation}]`, `rules_version`, `run_id`.
- A quarantined case produces **no plan**. The manager sees "Record needs correction" with remediation hints, never a partial plan.
- Remediation: the data steward fixes the source and re-ingests; the new Bronze record gets a new hash and passes normally. Quarantine items are never edited in place.
- Quarantine metrics (rate by gate, by source) feed monitoring; a spike is a drift trigger.

## 4. Privacy, RBAC and access

### 4.1 Data classification

| Class | Examples | Where it may live |
|---|---|---|
| C1 Restricted | Raw interview notes, committee inputs, leave reasons, identifiers (Aadhaar, phone) | Bronze, Quarantine only |
| C2 Confidential | Masked evidence text, appraisal ratings, calendar windows | Silver, OLTP, with RBAC |
| C3 Internal | Pseudonymised features, plan structure, aggregate metrics | OLAP, reports |
| C4 Public | Catalogue, rubric templates, JD text | Anywhere |

### 4.2 Field-level access matrix

| Data | Employee (self) | Manager | L&D partner | SME assessor | Promotion panel | Data steward |
|---|---|---|---|---|---|---|
| Own plan, rubric, dates | ✓ | ✓ (team) | aggregate | assigned module | ✓ (case pack) | ✗ |
| Gap summary (masked) | ✓ | ✓ | aggregate | ✗ | ✓ | ✗ |
| Raw interview notes | ✗ | Hiring manager only | ✗ | ✗ | ✗ | Bronze only |
| Appraisal and 360 text | Own summary | ✓ | ✗ | ✗ | ✓ | Bronze only |
| Promotion committee inputs | ✗ | ✗ | ✗ | ✗ | ✓ | Bronze only |
| Calendar and leave detail | Own | Window only, no reason | ✗ | ✗ | ✗ | Bronze only |
| Quarantine records | ✗ | Status and remediation only | ✗ | ✗ | ✗ | ✓ |

RBAC is enforced in the reporting layer (`reporting/` renders per role) and by restricting which
store each role's queries can reach. The demo renders the same plan as Employee and as Manager to show the difference.

## 5. DPDP Act 2023 alignment

| DPDP principle | Control in the design | Requirement |
|---|---|---|
| Lawful purpose and notice (s.4, s.5) | Each source tagged with `purpose` (onboarding, development, promotion support) and a consent or legitimate-use reference (employment, s.7) | FR-24 |
| Purpose limitation | Feature registry lists the allowed purpose per feature; promotion-only inputs are not used for onboarding | FR-27 |
| Data minimisation | Phone dropped; leave reason reduced to a category; names masked; pseudonymous keys in OLAP | FR-20 |
| Accuracy (s.8(3)) | Quality gates; conflicts surfaced to humans; employee can view and contest own data | FR-15 to FR-22 |
| Storage limitation (s.8(7)) | Retention class per layer; Bronze purge job design; quarantine expiry | FR-24 |
| Security safeguards (s.8(5)) | RBAC, restricted Bronze, no PII in logs, secrets in `.env` | NFR-04, NFR-09 |
| Rights of the data principal (s.11 to s.13) | Access (own plan and data summary), correction (re-ingest), erasure command removing a pseudonym across layers and logging the erasure | FR-24 |
| Breach notification | Runbook note: detect via PII scan, notify Data Protection Board and principals | Design only |
| Significant automated decisions | None: human approval required for all outputs (AIR-04) | AIR-04 |

Enterprise HR governance additions: SME assessors see only the modules assigned to them; promotion
panel inputs never feed onboarding features; all access to C1 data is logged.

## 6. Data quality metrics

| Metric | Definition | Target |
|---|---|---|
| Gate pass rate | Records passing all BLOCK gates / total | Tracked; alert on drop of 20% vs baseline |
| Quarantine precision | Quarantined records that truly have a defect (labelled set) | 100% |
| Quarantine recall | Defective records caught (labelled set) | 100% |
| PII leakage | PII findings in Silver, OLAP, outputs | 0 |
| Fallback rate | Records using a fallback (capacity, version remap) | Tracked; explained in report |
