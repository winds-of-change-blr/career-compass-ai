# 03.4 Synthetic Data Specification

Maps to the brief's "Additional Instructions" (four cases). All data is fictional. Names use an
obviously synthetic pattern and emails use `example.com`. Indian identifiers in Case 4 are
**format-valid but fake** (for example a number that passes the Aadhaar checksum but is generated).

## 1. Layout

```
data/synthetic/
  reference/
    catalogue_v3.json            # modules, hours, prereqs, skills, evaluation tasks
    rubric_templates_v2.json     # per track and module type
    jd_registry.json             # JD ids, versions, active flag, superseded_by
    skills_taxonomy.json         # skill ids, aliases, adjacency (for stack delta)
  case_1_onboarding/
  case_2_promotion/
  case_3_poc_shift/
  case_4_malformed/
  events/schedule_events.jsonl   # disruptions for the demo, plus one duplicate for idempotency
  gold/                          # expected gaps, modules, gate results per case (for evaluation)
```

Each case folder has a `manifest.yaml` listing its files, source system and contract per file, and
an `expected.yaml` with the gold labels used by tests.

## 2. Cases

### Case 1: New hire onboarding (Track A)

| File | Content |
|---|---|
| `resume.txt` | Java developer, 4 years: Java, Spring Boot, SQL, REST; no cloud or containers |
| `interview_feedback.json` | Positives: strong core Java, good problem solving. Areas of improvement: no cloud experience (severity 2), missing containerisation (severity 3) |
| `jd_cloud_java_dev_v2.json` | Reference to `JD-CJD` v2: Java (2), Spring Boot (2), AWS (2), Docker (2), Kubernetes (2), Observability (1) |
| `week1_notes.md` | "Owns the nightly reconciliation handoff from the legacy team", "Expected to join the on-call rota after month two", "Uses the legacy batch scheduler (Control-M) daily" |
| `hrms_profile.json` | Capacity 40 h, learning bandwidth 6 h/week |

Gold: gaps AWS, Docker, Kubernetes, Observability (from on-call `EXTENDS`), Batch scheduling (`EXTENDS`);
no gap for Java or Spring Boot. Event: crunch 6 → 1.5 h/week for two weeks.

### Case 2: Internal promotion (Track B)

| File | Content |
|---|---|
| `current_jd_senior_engineer_v1.json`, `target_jd_tech_lead_v1.json` | Target adds System Design (3), Cloud Architecture (2), Technical Leadership (2), Stakeholder Management (2) |
| `competency_matrix_tech_lead.json` | Competencies with weights and level descriptors |
| `appraisals_2024H1_2025H2.json` | Three cycles: ratings 3.5, 4.0, 4.2 out of 5; text strengths in delivery, improvement in design breadth |
| `feedback_360.json` | Peers and mentor: strong mentoring, needs to influence stakeholders |
| `delivery_history.json` | Five projects with role and outcome |
| `hrms_profile.json` | Bandwidth 4 h/week |

Gold: gaps System Design, Cloud Architecture (with prereq AWS), Leadership, Stakeholder Management.
Event: approved leave 2026-12-21 to 2027-01-01. Fairness check: same G-FIT values with and without the leave.

### Case 3: PoC or temporary assignment (Track C)

| File | Content |
|---|---|
| `current_stack.json` | Java, Spring Boot, PostgreSQL |
| `poc_brief.md` | Six-week PoC: event-driven ingestion on Node.js with Express and MongoDB; demo to client on 2026-12-28 |
| `kt_document.md` | KT from the previous team: API conventions, MongoDB collections, deployment script |
| `meeting_transcript.txt` | Kick-off call: client also expects a simple dashboard (an `EXTENDS` claim), and "no Kubernetes this phase" (a `CONFLICTS` claim vs the brief's optional K8s line) |
| `hrms_profile.json` | Bandwidth 10 h/week |

Gold: gaps Node.js, Express, MongoDB, Dashboarding (adhoc `EXTENDS`); conflict flagged for Kubernetes.
Events: bandwidth 10 → 4 h/week (at risk), then demo moved to 2027-01-15 (back on track).

### Case 4: Malformed and unsafe record

One record that trips several gates at once, each defect labelled in `expected.yaml`:

| Defect | Gate | Expected outcome |
|---|---|---|
| JD reference without version | G2 | BLOCK |
| Phone number in structured field | G6 | Drop |
| Aadhaar number in interview free text | G6 | BLOCK |
| "Strong Spark experience" and "No Spark experience" | G4 | WARN, listed |
| Learning bandwidth 55 h > capacity 40 h | G4 | BLOCK |
| `postTrainingScore: 92` present | G7 | Strip, logged |
| Track value `PROMO` (not in enum) in a second variant file | G1 | BLOCK |

Gold: the case is quarantined with all reason codes; no plan, no Silver rows, no PII in logs.

## 3. Schedule events file

`events/schedule_events.jsonl` contains the five demo events above plus one exact duplicate
(`EVT-001` again) and one event for an unknown case, to show idempotency and the E1 gate.

## 4. Optional: population for drift and fairness metrics

A generator script (`scripts/gen_population.py`, seeded) creates about 50 extra synthetic cases
across tracks, shift patterns and leave status, plus a second batch with a new JD version and a
new tech stack, so monitoring can show drift triggers and fairness parity. This is a Should item.
