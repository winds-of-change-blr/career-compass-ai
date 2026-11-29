# Plans before and after schedule disruption

Run `run-3f73a5db3b855a86` (as of 2026-11-30). All plans are DRAFTS: a human reviewer must approve; nothing here is an automatic promotion or probation decision.

## CASE-001 - NEW_HIRE_ONBOARDING

Version 1 -> 2. Weekly learning bandwidth 6.0h. Deadline: none. At risk: False -> False.

- v1->v2: **WORK_CRUNCH** (2026-12-14 to 2026-12-27, 1.5h/week); finish shifted +14 days; at risk False -> False.

| Module | Hours | Needs first | v1 start -> end | Latest start -> end | Finish shift (days) | Pass / reviewer |
|---|---|---|---|---|---|---|
| AWS | 16.0 | - | 2026-12-07 -> 2026-12-25 | 2026-12-07 -> 2027-01-08 | +14 | 70% / HIRING_MANAGER + Cloud SME |
| Docker | 10.0 | - | 2026-12-28 -> 2027-01-08 | 2027-01-11 -> 2027-01-22 | +14 | 70% / HIRING_MANAGER + Platform SME |
| Kubernetes | 14.0 | Docker | 2027-01-11 -> 2027-01-29 | 2027-01-25 -> 2027-02-12 | +14 | 70% / HIRING_MANAGER + Platform SME |

## CASE-002 - INTERNAL_PROMOTION

Version 1 -> 2. Weekly learning bandwidth 4.0h. Deadline: none. At risk: False -> False.

- v1->v2: **LEAVE** (2026-12-21 to 2027-01-01); finish shifted +14 days; at risk False -> False.

| Module | Hours | Needs first | v1 start -> end | Latest start -> end | Finish shift (days) | Pass / reviewer |
|---|---|---|---|---|---|---|
| System Design | 14.0 | - | 2026-12-07 -> 2027-01-01 | 2026-12-07 -> 2027-01-15 | +14 | 80% / PROMOTION_PANEL_SME + Architecture SME |
| AWS | 16.0 | - | 2027-01-04 -> 2027-01-29 | 2027-01-18 -> 2027-02-12 | +14 | 80% / PROMOTION_PANEL_SME + Cloud SME |
| Cloud Architecture | 16.0 | System Design, AWS | 2027-02-01 -> 2027-02-26 | 2027-02-15 -> 2027-03-12 | +14 | 80% / PROMOTION_PANEL_SME + Architecture SME |
| Leadership | 12.0 | - | 2027-03-01 -> 2027-03-19 | 2027-03-15 -> 2027-04-02 | +14 | 80% / PROMOTION_PANEL_SME + Engineering Leadership |

## CASE-003 - POC_SHIFT

Version 1 -> 3. Weekly learning bandwidth 10.0h. Deadline: 2026-12-28 -> 2027-01-15. At risk: False -> False.

- v1->v2: **BANDWIDTH_CHANGE** (from 2026-12-14, open-ended, 4h/week); finish shifted +14 days; at risk False -> True.
- v2->v3: **DEADLINE_SHIFT** (new deadline 2027-01-15); finish shifted +0 days; at risk True -> False.

| Module | Hours | Needs first | v1 start -> end | Latest start -> end | Finish shift (days) | Pass / reviewer |
|---|---|---|---|---|---|---|
| Node.js | 9.0 | - | 2026-12-07 -> 2026-12-11 | 2026-12-07 -> 2026-12-11 | +0 | 70% / POC_MANAGER + Backend SME |
| Express | 6.0 | Node.js | 2026-12-14 -> 2026-12-18 | 2026-12-14 -> 2026-12-25 | +7 | 70% / POC_MANAGER + Backend SME |
| MongoDB | 7.5 | Node.js | 2026-12-21 -> 2026-12-25 | 2026-12-28 -> 2027-01-08 | +14 | 70% / POC_MANAGER + Data SME |

## CASE-005 - NEW_HIRE_ONBOARDING

Version 1 -> 1. Weekly learning bandwidth 4.0h. Deadline: none. At risk: False -> False.


| Module | Hours | Needs first | v1 start -> end | Latest start -> end | Finish shift (days) | Pass / reviewer |
|---|---|---|---|---|---|---|
| Spark | 16.0 | - | 2026-12-07 -> 2027-01-01 | 2026-12-07 -> 2027-01-01 | +0 | 70% / HIRING_MANAGER + Data SME |
