"""Role-based field visibility (DPDP data-minimisation / purpose limitation)."""
from __future__ import annotations

from typing import Optional

ROLES = ("HR_ADMIN", "L_AND_D_PARTNER", "MANAGER", "SME_ASSESSOR", "EMPLOYEE")

_COMMON = {"employee_id", "display_name", "current_role", "transition_type",
           "current_skills", "target_jd"}

# Fields each role may see on a Silver record. None = everything.
_RECORD_ALLOW: dict[str, Optional[set]] = {
    "HR_ADMIN": None,
    "L_AND_D_PARTNER": _COMMON | {"weekly_capacity_hours", "learning_bandwidth_hours",
                                   "capacity_source", "project_brief", "poc_deadline", "as_of"},
    # Managers do not see interview notes, 360 text, appraisal scores or contact details.
    "MANAGER": _COMMON | {"learning_bandwidth_hours", "project_brief", "poc_deadline"},
    "SME_ASSESSOR": {"employee_id", "display_name", "target_jd", "current_skills"},
    # Employees see their own profile, but not committee inputs (appraisal / 360 / interview notes).
    "EMPLOYEE": _COMMON | {"learning_bandwidth_hours", "weekly_capacity_hours", "project_brief",
                            "poc_deadline", "email_masked", "week1_unsaid_notes"},
}

# Calendar details (why someone is unavailable) are restricted.
_CALENDAR_REASON_ROLES = {"HR_ADMIN", "L_AND_D_PARTNER"}


def _check(role: str) -> None:
    if role not in ROLES:
        raise PermissionError(f"UNKNOWN_ROLE:{role}")


def view_record(record: dict, role: str) -> dict:
    _check(role)
    allow = _RECORD_ALLOW[role]
    return dict(record) if allow is None else {k: v for k, v in record.items() if k in allow}


def view_plan(plan: dict, role: str) -> dict:
    _check(role)
    out = dict(plan)
    if role not in _CALENDAR_REASON_ROLES:
        out["overrides"] = [{**e, "reason": "[restricted]"} for e in plan.get("overrides", [])]
    if role == "SME_ASSESSOR":
        out["modules"] = [
            {k: m[k] for k in ("module_id", "skill", "title", "rubric", "checkpoint_date")}
            for m in plan.get("modules", [])
        ]
        for k in ("overrides", "applied_events", "notes"):
            out.pop(k, None)
    return out
