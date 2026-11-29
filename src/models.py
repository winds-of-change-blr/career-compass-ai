"""Domain models. All timeline-bearing objects are plain dataclasses that round-trip through JSON."""
from __future__ import annotations

from dataclasses import dataclass, field, fields, is_dataclass
from datetime import date
from typing import Any, Optional

TRANSITION_TYPES = ("NEW_HIRE_ONBOARDING", "INTERNAL_PROMOTION", "POC_SHIFT")
EVENT_TYPES = ("WORK_CRUNCH", "LEAVE", "BANDWIDTH_CHANGE", "DEADLINE_SHIFT")


def to_jsonable(obj: Any) -> Any:
    if is_dataclass(obj) and not isinstance(obj, type):
        return {f.name: to_jsonable(getattr(obj, f.name)) for f in fields(obj)}
    if isinstance(obj, dict):
        return {k: to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_jsonable(v) for v in obj]
    if isinstance(obj, date):
        return obj.isoformat()
    return obj


def _d(value: Any) -> Optional[date]:
    return date.fromisoformat(value) if isinstance(value, str) else value


# ------------------------------------------------------------------ employee data
@dataclass
class JobDescription:
    role: str
    required_skills: list[str]
    version: str


@dataclass
class EmployeeRecord:
    """Validated, privacy-scrubbed record (the Silver layer)."""
    employee_id: str
    employee_ref: str                 # salted pseudonym used in analytics tables
    display_name: str
    email_masked: str
    current_role: str
    transition_type: str
    current_skills: list[str]
    target_jd: JobDescription
    weekly_capacity_hours: float
    learning_bandwidth_hours: float
    capacity_source: str              # FEED | DEFAULT_FALLBACK | EVENT
    interview_positives: list[str] = field(default_factory=list)
    interview_gaps: list[str] = field(default_factory=list)
    week1_unsaid_notes: list[str] = field(default_factory=list)
    appraisal_score: Optional[float] = None
    feedback_360: str = ""
    project_brief: str = ""
    poc_deadline: Optional[date] = None
    source: str = "UNKNOWN"
    record_timestamp: Optional[str] = None
    as_of: Optional[date] = None
    pii_masked: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return to_jsonable(self)

    @classmethod
    def from_dict(cls, d: dict) -> "EmployeeRecord":
        d = dict(d)
        d["target_jd"] = JobDescription(**d["target_jd"])
        d["poc_deadline"] = _d(d.get("poc_deadline"))
        d["as_of"] = _d(d.get("as_of"))
        return cls(**d)


@dataclass
class FeatureRow:
    employee_id: str
    as_of: date
    feature_set_version: str
    source_hash: str
    values: dict

    def to_dict(self) -> dict:
        return to_jsonable(self)

    @classmethod
    def from_dict(cls, d: dict) -> "FeatureRow":
        d = dict(d)
        d["as_of"] = _d(d["as_of"])
        return cls(**d)


# ------------------------------------------------------------------ plan
@dataclass
class Rubric:
    task: str
    evaluation_style: str
    pass_threshold: int
    reviewer_role: str
    sme_group: str
    signoff_required: bool = True


@dataclass
class Allocation:
    week_start: date
    hours: float


@dataclass
class Module:
    module_id: str
    skill: str
    title: str
    hours: float
    prerequisites: list[str]              # skills of modules in this plan that must finish first
    rubric: Rubric
    added_as_prerequisite_of: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    checkpoint_date: Optional[date] = None
    allocations: list[Allocation] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict) -> "Module":
        d = dict(d)
        d["rubric"] = Rubric(**d["rubric"])
        d["allocations"] = [Allocation(_d(a["week_start"]), a["hours"]) for a in d.get("allocations", [])]
        for k in ("start_date", "end_date", "checkpoint_date"):
            d[k] = _d(d.get(k))
        return cls(**d)


@dataclass
class ScheduleEvent:
    event_id: str
    employee_id: str
    event_type: str
    received_on: date
    effective_from: Optional[date] = None
    effective_to: Optional[date] = None
    hours_per_week: Optional[float] = None
    new_deadline: Optional[date] = None
    reason: str = ""

    @classmethod
    def from_dict(cls, d: dict) -> "ScheduleEvent":
        d = dict(d)
        for k in ("received_on", "effective_from", "effective_to", "new_deadline"):
            d[k] = _d(d.get(k))
        return cls(**d)


@dataclass
class Plan:
    employee_id: str
    track: str
    version: int
    status: str
    created_as_of: date
    start_week: date
    base_bandwidth: float
    modules: list[Module]
    deadline: Optional[date] = None
    at_risk: bool = False
    overrides: list[ScheduleEvent] = field(default_factory=list)
    applied_events: list[str] = field(default_factory=list)
    parent_version: Optional[int] = None
    requires_human_approval: bool = True      # AI drafts; a human approves. Never auto-approved.
    approval: Optional[dict] = None
    notes: list[str] = field(default_factory=list)
    planner_version: str = ""
    feature_set_version: str = ""
    catalogue_version: str = ""

    @property
    def planned_finish(self) -> Optional[date]:
        ends = [m.end_date for m in self.modules if m.end_date]
        return max(ends) if ends else None

    def to_dict(self) -> dict:
        return to_jsonable(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Plan":
        d = dict(d)
        d["modules"] = [Module.from_dict(m) for m in d["modules"]]
        d["overrides"] = [ScheduleEvent.from_dict(e) for e in d.get("overrides", [])]
        for k in ("created_as_of", "start_week", "deadline"):
            d[k] = _d(d.get(k))
        return cls(**d)
