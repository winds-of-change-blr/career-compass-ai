"""Customised, prerequisite-aware plan generation with per-module evaluation rubrics."""
from __future__ import annotations

import heapq
import re
from datetime import date
from typing import Optional

from .catalogue import Catalogue, CatalogueError
from .config import PLANNER_VERSION
from .models import EmployeeRecord, FeatureRow, Module, Plan, Rubric
from .scheduler import ScheduleEngine
from .storage import VectorStore
from .utils import norm_skill


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


class Planner:
    def __init__(self, catalogue: Catalogue, engine: ScheduleEngine, vector: Optional[VectorStore] = None):
        self.cat, self.engine, self.vector = catalogue, engine, vector

    @staticmethod
    def _signal_text(rec: EmployeeRecord) -> str:
        """Track-specific text that raises the priority of matching modules (positives are ignored)."""
        if rec.transition_type == "NEW_HIRE_ONBOARDING":
            return " ".join(rec.interview_gaps + rec.week1_unsaid_notes).lower()
        if rec.transition_type == "INTERNAL_PROMOTION":
            return rec.feedback_360.lower()
        return rec.project_brief.lower()

    def build(self, rec: EmployeeRecord, row: FeatureRow, as_of: date) -> Plan:
        track = rec.transition_type
        policy = self.cat.policy(track)
        missing: list[str] = row.values["missing_skills"]
        current = {norm_skill(s) for s in rec.current_skills}
        closure = self.cat.closure(missing, current)
        notes: list[str] = []
        if rec.capacity_source == "DEFAULT_FALLBACK":
            notes.append("CAPACITY_DEFAULTED:schedule feed missing, default weekly learning hours used")

        jd_index = {norm_skill(s): i for i, s in enumerate(rec.target_jd.required_skills)}
        display = {norm_skill(s): s for s in missing}
        text = self._signal_text(rec)

        def base_index(key: str) -> float:
            dep = closure[key]
            return jd_index.get(key, len(jd_index)) if dep is None else base_index(norm_skill(dep)) - 0.5

        entries: dict[str, dict] = {}
        prio: dict[str, float] = {}
        for key in closure:
            entry = self.cat.get(key)
            if entry is None:                                    # unknown skill: vector-nearest fallback
                name = display.get(key, key)
                near = self.vector.query(name, 1) if self.vector and self.vector.docs else []
                notes.append(f"CATALOGUE_FALLBACK:{name} (closest module: {near[0][1] if near else 'none'})")
                entry = {"skill": name, "title": f"Self-paced primer: {name}", "hours": 8,
                         "prerequisites": [], "keywords": [], "sme_group": "Domain SME",
                         "evaluation_task": f"Demonstrate {name} through a short hands-on exercise"}
            entries[key] = entry
            hit = any(kw in text for kw in [key] + list(entry.get("keywords", [])))
            prio[key] = base_index(key) - (10 if hit else 0)

        deps = {k: {norm_skill(p) for p in entries[k]["prerequisites"] if norm_skill(p) in closure} for k in closure}
        ready = [(prio[k], k) for k in closure if not deps[k]]
        heapq.heapify(ready)
        queued = {k for _, k in ready}
        order: list[str] = []
        while ready:
            _, k = heapq.heappop(ready)
            order.append(k)
            for other in closure:
                if other not in queued and deps[other] <= set(order):
                    queued.add(other)
                    heapq.heappush(ready, (prio[other], other))
        if len(order) != len(closure):
            raise CatalogueError("PREREQUISITE_CYCLE")

        modules: list[Module] = []
        for n, key in enumerate(order, start=1):
            e = entries[key]
            dep = closure[key]
            modules.append(Module(
                module_id=f"M{n}-{_slug(e['skill'])}",
                skill=e["skill"],
                title=e["title"],
                hours=self.cat.hours_for(key, track) if self.cat.get(key) else max(1.0, round(8 * policy["hours_multiplier"] * 2) / 2),
                prerequisites=[entries[p]["skill"] for p in sorted(deps[key], key=order.index)],
                added_as_prerequisite_of=entries[norm_skill(dep)]["skill"] if dep else None,
                rubric=Rubric(task=e["evaluation_task"], evaluation_style=policy["evaluation_style"],
                              pass_threshold=policy["pass_threshold"], reviewer_role=policy["reviewer_role"],
                              sme_group=e.get("sme_group", "Domain SME")),
            ))

        plan = Plan(
            employee_id=rec.employee_id, track=track, version=1, status="DRAFT_PENDING_REVIEW",
            created_as_of=as_of, start_week=as_of, base_bandwidth=rec.learning_bandwidth_hours,
            modules=modules, deadline=rec.poc_deadline, notes=notes,
            planner_version=PLANNER_VERSION, feature_set_version=row.feature_set_version,
            catalogue_version=self.cat.version,
        )
        return self.engine.initial_schedule(plan, as_of)
