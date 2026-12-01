"""Unified feature logic + feature store.

ONE code path (`compute_features`) is used for batch, on-demand and event-driven runs, and both the
online (OLTP) and offline (OLAP) copies are written from the same FeatureRow. That is the training-
serving-skew safeguard; `FeatureStore.check_skew` proves it by recomputing and comparing.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional

from .catalogue import Catalogue
from .config import FEATURE_SET_VERSION, pseudonymise
from .models import EmployeeRecord, FeatureRow
from .storage import OLTPStore, WarehouseStore
from .utils import next_monday, norm_skill, stable_hash

NEG_MARKERS = ("needs", "lack", "improve", "gap", "weak", "missing", "limited")


@dataclass(frozen=True)
class FeatureDef:
    name: str
    group: str
    source: str
    formula: str
    safeguards: str


FEATURE_REGISTRY: tuple[FeatureDef, ...] = (
    FeatureDef("missing_skills", "fitment", "target JD + current skills",
               "JD skills (in JD order) not in current skills, case/space-normalised",
               "Ordered by JD, not by set iteration => deterministic. Uses only data available at as_of."),
    FeatureDef("skill_gap_count", "fitment", "derived", "len(missing_skills)", "No capacity/leave inputs (fairness)."),
    FeatureDef("gap_score", "fitment", "derived", "skill_gap_count / distinct required skills", "No capacity/leave inputs (fairness)."),
    FeatureDef("skill_match_score", "fitment", "derived", "1 - gap_score", "No capacity/leave inputs (fairness)."),
    FeatureDef("improvement_severity", "fitment", "interview gaps / 360 text",
               "NEW_HIRE: gaps/(gaps+positives); PROMOTION: min(1, negative-marker hits/3); POC: 0",
               "Feedback text captured before as_of only; outcome fields are dropped by the quality gate."),
    FeatureDef("appraisal_strength", "fitment", "performance data", "lastAppraisalScore / 5 (promotion only)", "Past appraisals only."),
    FeatureDef("promotion_readiness_gap", "fitment", "derived", "1 - appraisal_strength * skill_match_score (promotion only)", "Never uses promotion outcome."),
    FeatureDef("stack_delta", "fitment", "target platform vs current stack", "missing / required (PoC only)", "Stack skills only."),
    FeatureDef("unsaid_responsibility_count", "fitment", "Week-1 unsaid notes", "number of undocumented expectations noted", "Provenance kept in Silver."),
    FeatureDef("weekly_learning_hours", "capacity", "schedule feed", "learning bandwidth hours/week", "Used ONLY by the scheduler, never by fitment scores (no penalty for leave/shift duty)."),
    FeatureDef("capacity_source", "capacity", "schedule feed", "FEED | DEFAULT_FALLBACK | EVENT", "Fallback is flagged, never silent."),
    FeatureDef("completed_learning_hours", "capacity", "schedule (plan allocations)", "hours already delivered before as_of; 0 at plan creation", "Derived from frozen past weeks only."),
    FeatureDef("est_learning_hours", "capacity", "catalogue", "(sum of module hours for missing skills + prerequisites x track multiplier) - completed_learning_hours", "Catalogue hash is part of the source hash."),
    FeatureDef("est_weeks_to_complete", "capacity", "derived", "est_learning_hours / weekly_learning_hours", "None when bandwidth is 0."),
    FeatureDef("ramp_urgency", "capacity", "PoC deadline", "est_weeks_to_complete / weeks until deadline (PoC only; >1 = at risk, capped at 99)", "Deadline known at as_of only."),
)


def _fitment(rec: EmployeeRecord) -> dict:
    """Fitment features. Deliberately takes NO capacity, leave or shift inputs."""
    cur = {norm_skill(s) for s in rec.current_skills}
    seen: set[str] = set()
    missing: list[str] = []
    for s in rec.target_jd.required_skills:
        k = norm_skill(s)
        if k not in cur and k not in seen:
            missing.append(s)
            seen.add(k)
    n_req = len({norm_skill(s) for s in rec.target_jd.required_skills})
    gap = round(len(missing) / n_req, 4) if n_req else 0.0

    sev: float = 0.0
    if rec.transition_type == "NEW_HIRE_ONBOARDING":
        tot = len(rec.interview_gaps) + len(rec.interview_positives)
        sev = round(len(rec.interview_gaps) / tot, 4) if tot else 0.0
    elif rec.transition_type == "INTERNAL_PROMOTION":
        hits = sum(rec.feedback_360.lower().count(m) for m in NEG_MARKERS)
        sev = round(min(1.0, hits / 3), 4)

    strength = round(rec.appraisal_score / 5, 4) if rec.appraisal_score is not None else None
    return {
        "missing_skills": missing,
        "skill_gap_count": len(missing),
        "gap_score": gap,
        "skill_match_score": round(1 - gap, 4),
        "improvement_severity": sev,
        "appraisal_strength": strength,
        "promotion_readiness_gap": (round(1 - strength * (1 - gap), 4)
                                    if rec.transition_type == "INTERNAL_PROMOTION" and strength is not None else None),
        "stack_delta": gap if rec.transition_type == "POC_SHIFT" else None,
        "unsaid_responsibility_count": len(rec.week1_unsaid_notes),
    }


def _capacity(rec: EmployeeRecord, missing: list[str], cat: Catalogue, as_of: date,
              completed_hours: float = 0.0) -> dict:
    cur = {norm_skill(s) for s in rec.current_skills}
    closure = cat.closure(missing, cur)
    total = sum(cat.hours_for(k, rec.transition_type) for k in closure)
    est = round(max(0.0, total - completed_hours), 2)
    bw = rec.learning_bandwidth_hours
    est_weeks = round(est / bw, 2) if bw > 0 else None
    urgency: Optional[float] = None
    if rec.transition_type == "POC_SHIFT" and rec.poc_deadline and est_weeks is not None:
        weeks_left = (rec.poc_deadline - next_monday(as_of)).days / 7
        urgency = 99.0 if weeks_left <= 0 else round(min(99.0, est_weeks / weeks_left), 2)
    return {
        "weekly_learning_hours": bw,
        "capacity_source": rec.capacity_source,
        "completed_learning_hours": round(completed_hours, 2),
        "est_learning_hours": est,
        "est_weeks_to_complete": est_weeks,
        "ramp_urgency": urgency,
    }


def compute_features(rec: EmployeeRecord, cat: Catalogue, as_of: date,
                     completed_hours: float = 0.0) -> FeatureRow:
    fit = _fitment(rec)
    cap = _capacity(rec, fit["missing_skills"], cat, as_of, completed_hours)
    source_hash = stable_hash({
        "jd": [rec.target_jd.role, rec.target_jd.version, rec.target_jd.required_skills],
        "skills": rec.current_skills, "pos": rec.interview_positives, "gaps": rec.interview_gaps,
        "unsaid": rec.week1_unsaid_notes, "appraisal": rec.appraisal_score, "f360": rec.feedback_360,
        "deadline": rec.poc_deadline, "bw": rec.learning_bandwidth_hours, "track": rec.transition_type,
        "catalogue": cat.hash, "as_of": as_of, "completed": completed_hours,
    })
    return FeatureRow(rec.employee_id, as_of, FEATURE_SET_VERSION, source_hash, {**fit, **cap})


class FeatureStore:
    """Online copy in OLTP (latest per employee) + offline history in OLAP (point-in-time queryable)."""

    def __init__(self, oltp: OLTPStore, warehouse: WarehouseStore):
        self.oltp, self.warehouse = oltp, warehouse

    def put(self, row: FeatureRow, context: Optional[dict] = None) -> None:
        current = self.oltp.get_online_feature(row.employee_id)
        if current is None or row.as_of >= current.as_of:      # never let a late, older row overwrite
            self.oltp.put_online_feature(row)
        self.warehouse.append("feature_history", {
            "employee_ref": pseudonymise(row.employee_id), "as_of": str(row.as_of),
            "feature_set_version": row.feature_set_version, "source_hash": row.source_hash,
            "values": row.values, **(context or {}),
        })

    def get_online(self, employee_id: str) -> Optional[FeatureRow]:
        return self.oltp.get_online_feature(employee_id)

    def get_offline_as_of(self, employee_id: str, as_of: date) -> Optional[dict]:
        """Point-in-time read: latest row with row.as_of <= as_of (rows from the 'future' are invisible)."""
        ref = pseudonymise(employee_id)
        rows = [r for r in self.warehouse.read("feature_history")
                if r["employee_ref"] == ref and r["as_of"] <= str(as_of)]
        return max(rows, key=lambda r: r["as_of"]) if rows else None

    def check_skew(self, rec: EmployeeRecord, cat: Catalogue) -> list[str]:
        """Names of features whose online value differs from a fresh recomputation (empty = no skew)."""
        online = self.get_online(rec.employee_id)
        if online is None:
            return ["<no online row>"]
        fresh = compute_features(rec, cat, online.as_of, online.values.get("completed_learning_hours", 0.0))
        return sorted(k for k in fresh.values if fresh.values[k] != online.values.get(k))
