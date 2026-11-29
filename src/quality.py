"""Data-quality gates: schema, versions, contradictions, staleness, leakage and PII.

Gates collect *every* failure (no fail-fast) so one quarantine record explains all the problems.
Government IDs or PII found in free text => quarantine. A structured phone number is not needed
by the pipeline, so it is dropped (data minimisation) and the record continues with a warning.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Optional

from .config import DEFAULT_BANDWIDTH_HOURS, LEAKAGE_FIELDS, MAX_RECORD_AGE_DAYS, pseudonymise
from .models import TRANSITION_TYPES, EmployeeRecord, JobDescription
from .utils import iter_strings, mask_email, norm_skill, sanitize_text

# Structured fields that legitimately hold identifiers/dates; skipped by the free-text PII scan.
STRUCTURED_PATHS = {"id", "email", "phone", "pocDeadline", "targetJD.version",
                    "metadata.timestamp", "transitionType"}
_EMAIL_RX = re.compile(r"^[\w.+-]+@[\w-]+(?:\.[\w-]+)+$")


@dataclass
class GateResult:
    record_id: str
    ok: bool
    record: Optional[EmployeeRecord] = None
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _dedupe(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


def _skill_rx(skill: str) -> str:
    return rf"(?<![\w]){re.escape(norm_skill(skill))}(?![\w])"


def validate(raw: Any, jd_registry: dict, as_of: date) -> GateResult:
    if not isinstance(raw, dict):
        return GateResult("UNKNOWN", False, errors=["INVALID_SCHEMA:not_an_object"])

    errors: list[str] = []
    warnings: list[str] = []
    masked: list[str] = []
    rid = str(raw.get("id") or "UNKNOWN")

    # ---- 1. schema --------------------------------------------------------------
    for key in ("id", "name", "email", "currentRole", "transitionType", "targetJD"):
        if not raw.get(key):
            errors.append(f"MISSING_FIELD:{key}")
    if raw.get("email") and not (isinstance(raw["email"], str) and _EMAIL_RX.match(raw["email"])):
        errors.append("INVALID_FIELD:email")
    track = raw.get("transitionType")
    if track and track not in TRANSITION_TYPES:
        errors.append("INVALID_TRANSITION_TYPE")

    jd = raw.get("targetJD")
    role = version = None
    required: list[str] = []
    if isinstance(jd, dict):
        role, version = jd.get("role"), jd.get("version")
        skills = jd.get("requiredSkills")
        if not isinstance(role, str) or not role.strip():
            errors.append("MISSING_FIELD:targetJD.role")
        if isinstance(skills, list) and skills and all(isinstance(s, str) and s.strip() for s in skills):
            required = skills
        else:
            errors.append("MISSING_TARGET_JD_SKILLS")
        # ---- 2. JD version ------------------------------------------------------
        if not version:
            errors.append("MISSING_JD_VERSION")
        elif isinstance(role, str):
            current = jd_registry.get(role)
            if current is None:
                errors.append("UNKNOWN_JD_ROLE")
            elif str(version) != current:
                errors.append(f"JD_VERSION_OUTDATED:{version}->{current}")
    elif jd:
        errors.append("INVALID_SCHEMA:targetJD")

    current_skills = raw.get("currentSkills", [])
    if not isinstance(current_skills, list) or not all(isinstance(s, str) for s in current_skills):
        errors.append("INVALID_SCHEMA:currentSkills")
        current_skills = []

    cap = raw.get("weeklyCapacityHours", 40.0)
    if not _num(cap) or not 0 < cap <= 80:
        errors.append("INVALID_NUMERIC:weeklyCapacityHours")
        cap = 40.0
    bw = raw.get("learningBandwidthHours")
    capacity_source = "FEED"
    if bw is None:
        warnings.append("MISSING_SCHEDULE_FEED:learningBandwidthHours->DEFAULT")
        bw, capacity_source = DEFAULT_BANDWIDTH_HOURS, "DEFAULT_FALLBACK"
    elif not _num(bw) or bw <= 0:
        errors.append("INVALID_NUMERIC:learningBandwidthHours")
        bw = DEFAULT_BANDWIDTH_HOURS
    elif bw > cap:
        errors.append("CONTRADICTORY_CAPACITY:bandwidth_exceeds_weekly_capacity")

    # ---- 3. track-specific mandatory inputs ---------------------------------------
    positives: list[str] = []
    gaps: list[str] = []
    appraisal: Optional[float] = None
    f360 = brief = ""
    deadline: Optional[date] = None
    if track == "NEW_HIRE_ONBOARDING":
        fb = raw.get("interviewFeedback")
        if isinstance(fb, dict) and isinstance(fb.get("positives"), list) and isinstance(fb.get("gaps"), list):
            positives = [str(x) for x in fb["positives"]]
            gaps = [str(x) for x in fb["gaps"]]
        else:
            errors.append("MISSING_TRACK_INPUT:interviewFeedback")
    elif track == "INTERNAL_PROMOTION":
        perf = raw.get("performanceData")
        if not isinstance(perf, dict) or "lastAppraisalScore" not in perf:
            errors.append("MISSING_TRACK_INPUT:performanceData")
        elif not _num(perf["lastAppraisalScore"]) or not 0 <= perf["lastAppraisalScore"] <= 5:
            errors.append("INVALID_APPRAISAL_SCORE")
        else:
            appraisal = float(perf["lastAppraisalScore"])
            f360 = str(perf.get("360Feedback", ""))
    elif track == "POC_SHIFT":
        brief = raw.get("projectBrief") if isinstance(raw.get("projectBrief"), str) else ""
        if not brief.strip():
            errors.append("MISSING_TRACK_INPUT:projectBrief")
        try:
            deadline = date.fromisoformat(str(raw.get("pocDeadline")))
            if deadline < as_of:
                errors.append("INVALID_POC_DEADLINE:in_past")
        except ValueError:
            errors.append("MISSING_TRACK_INPUT:pocDeadline")

    unsaid = raw.get("week1UnsaidExpectations", [])
    unsaid = [str(x) for x in unsaid] if isinstance(unsaid, list) else []

    # ---- 4. contradictions in feedback ---------------------------------------------
    for s in {norm_skill(x): x for x in required + current_skills}.values():
        rx = re.compile(_skill_rx(s))
        if any(rx.search(p.lower()) for p in positives) and any(rx.search(g.lower()) for g in gaps):
            errors.append(f"CONFLICTING_FEEDBACK:{norm_skill(s)}")
    for s in current_skills:
        neg = re.compile(rf"\b(no|missing|lacks?|without)\b[^.;]*{_skill_rx(s)}")
        if any(neg.search(g.lower()) for g in gaps):
            errors.append(f"CONTRADICTS_CURRENT_SKILLS:{norm_skill(s)}")

    # ---- 5. timestamps (staleness + future-dated = leakage guard) -----------------
    meta = raw.get("metadata") if isinstance(raw.get("metadata"), dict) else {}
    ts = meta.get("timestamp")
    if not ts:
        warnings.append("MISSING_TIMESTAMP")
    else:
        try:
            ts_date = datetime.fromisoformat(str(ts).replace("Z", "+00:00")).date()
            if ts_date > as_of:
                errors.append("FUTURE_TIMESTAMP")
            elif (as_of - ts_date).days > MAX_RECORD_AGE_DAYS:
                errors.append("STALE_RECORD")
        except ValueError:
            errors.append("INVALID_TIMESTAMP")
    if not meta.get("source"):
        warnings.append("MISSING_SOURCE")

    # ---- 6. leakage: outcome fields are dropped, never read ------------------------
    nested = [raw] + [v for v in (raw.get("performanceData"), meta) if isinstance(v, dict)]
    for key in LEAKAGE_FIELDS:
        if any(key in d for d in nested):
            warnings.append(f"LEAKAGE_FIELD_DROPPED:{key}")

    # ---- 7. PII ----------------------------------------------------------------------
    for path, text in iter_strings(raw):
        if path in STRUCTURED_PATHS:
            continue
        _, kinds = sanitize_text(text)
        errors.extend(f"PII_IN_FREE_TEXT:{path}:{k}" for k in kinds)
    if raw.get("phone"):
        masked.append("PHONE")
        warnings.append("PII_MASKED:phone")

    errors, warnings = _dedupe(errors), _dedupe(warnings)
    if errors:
        return GateResult(rid, False, errors=errors, warnings=warnings)

    record = EmployeeRecord(
        employee_id=rid,
        employee_ref=pseudonymise(rid),
        display_name=str(raw["name"]),
        email_masked=mask_email(raw["email"]),
        current_role=str(raw["currentRole"]),
        transition_type=track,
        current_skills=list(current_skills),
        target_jd=JobDescription(role=role, required_skills=list(required), version=str(version)),
        weekly_capacity_hours=float(cap),
        learning_bandwidth_hours=float(bw),
        capacity_source=capacity_source,
        interview_positives=positives,
        interview_gaps=gaps,
        week1_unsaid_notes=unsaid,
        appraisal_score=appraisal,
        feedback_360=f360,
        project_brief=brief,
        poc_deadline=deadline,
        source=str(meta.get("source", "UNKNOWN")),
        record_timestamp=ts,
        as_of=as_of,
        pii_masked=masked,
        warnings=warnings,
    )
    return GateResult(rid, True, record=record, warnings=warnings)
