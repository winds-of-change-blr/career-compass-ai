"""Hours-based, prerequisite-safe scheduling and the event-driven recalculation engine.

Model: modules run one after another in prerequisite order. Each week offers `week_hours` of learning
time (base bandwidth, reduced by crunch/leave windows or replaced by a bandwidth change). A module
consumes hours week by week; the next module starts the following week, so a prerequisite always
finishes strictly before its dependents start. Recalculation never mutates the old plan: it returns a
new version plus a timeline diff, and already-completed weeks are frozen.
"""
from __future__ import annotations

import copy
from collections import deque
from datetime import date, timedelta
from typing import Callable, Optional

from .config import EVAL_LAG_DAYS, MAX_SCHEDULE_WEEKS
from .models import EVENT_TYPES, Allocation, Plan, ScheduleEvent
from .utils import next_monday

EPS = 1e-6


class ScheduleError(Exception):
    pass


def _opt_date(v) -> Optional[date]:
    return date.fromisoformat(v) if isinstance(v, str) else None


def parse_event(d: dict) -> ScheduleEvent:
    """Validate and parse a raw schedule event; raises ValueError('INVALID_EVENT:...')."""
    try:
        etype = d["event_type"]
        if etype not in EVENT_TYPES:
            raise ValueError(f"unknown event_type {etype}")
        ev = ScheduleEvent(
            event_id=str(d["event_id"]), employee_id=str(d["employee_id"]), event_type=etype,
            received_on=date.fromisoformat(d["received_on"]),
            effective_from=_opt_date(d.get("effective_from")), effective_to=_opt_date(d.get("effective_to")),
            hours_per_week=d.get("hours_per_week"), new_deadline=_opt_date(d.get("new_deadline")),
            reason=str(d.get("reason", "")),
        )
        hours_ok = isinstance(ev.hours_per_week, (int, float)) and not isinstance(ev.hours_per_week, bool)
        if etype == "DEADLINE_SHIFT":
            if ev.new_deadline is None:
                raise ValueError("new_deadline required")
        else:
            if ev.effective_from is None:
                raise ValueError("effective_from required")
            if etype in ("WORK_CRUNCH", "LEAVE") and (ev.effective_to is None or ev.effective_to < ev.effective_from):
                raise ValueError("effective_to required and >= effective_from")
            if etype in ("WORK_CRUNCH", "BANDWIDTH_CHANGE") and not (hours_ok and ev.hours_per_week >= 0):
                raise ValueError("hours_per_week must be a non-negative number")
            if etype == "BANDWIDTH_CHANGE" and ev.hours_per_week == 0:
                raise ValueError("BANDWIDTH_CHANGE must be > 0 (use LEAVE for no availability)")
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"INVALID_EVENT:{type(exc).__name__}:{exc}") from exc
    return ev


class EventBus:
    """Minimal in-process event bus: publish() enqueues, drain() delivers to subscribers in order."""
    def __init__(self):
        self._queue: deque = deque()
        self._handlers: list[Callable] = []

    def subscribe(self, handler: Callable) -> None:
        self._handlers.append(handler)

    def publish(self, event) -> None:
        self._queue.append(event)

    def drain(self, on_error: Optional[Callable] = None) -> int:
        n = 0
        while self._queue:
            ev = self._queue.popleft()
            for h in self._handlers:
                try:
                    h(ev)
                    n += 1
                except Exception as exc:                      # a bad event must not stop the listener
                    if on_error is None:
                        raise
                    on_error(ev, exc)
        return n


class ScheduleEngine:
    # ---------------------------------------------------------------- capacity model
    @staticmethod
    def _leave_workdays(ev: ScheduleEvent, week_start: date) -> int:
        lo, hi = max(ev.effective_from, week_start), min(ev.effective_to, week_start + timedelta(days=4))
        return sum(1 for i in range((hi - lo).days + 1) if (lo + timedelta(days=i)).weekday() < 5) if hi >= lo else 0

    def week_hours(self, plan: Plan, week_start: date) -> float:
        hours = plan.base_bandwidth
        week_end = week_start + timedelta(days=6)
        for ev in plan.overrides:
            if ev.effective_from > week_end or (ev.effective_to is not None and ev.effective_to < week_start):
                continue
            if ev.event_type == "BANDWIDTH_CHANGE":
                hours = ev.hours_per_week
            elif ev.event_type == "WORK_CRUNCH":
                hours = min(hours, ev.hours_per_week)
            elif ev.event_type == "LEAVE":
                hours *= 1 - self._leave_workdays(ev, week_start) / 5
        return round(hours, 4)

    # ---------------------------------------------------------------- allocation
    def _allocate(self, plan: Plan, from_week: date) -> None:
        """(Re)schedule everything from `from_week`; earlier allocations are frozen history."""
        cursor = from_week
        for m in plan.modules:
            kept = [a for a in m.allocations if a.week_start < from_week]
            remaining = round(m.hours - sum(a.hours for a in kept), 4)
            fresh: list[Allocation] = []
            if remaining > EPS:
                week, guard = max(cursor, from_week), 0
                while remaining > EPS:
                    use = min(self.week_hours(plan, week), remaining)
                    if use > EPS:
                        fresh.append(Allocation(week, round(use, 2)))
                        remaining = round(remaining - use, 4)
                    week += timedelta(days=7)
                    guard += 1
                    if guard > MAX_SCHEDULE_WEEKS:
                        raise ScheduleError(f"MODULE_NEVER_COMPLETES:{m.module_id}")
                cursor = week                                    # next module starts the week after
            m.allocations = kept + fresh
            if m.allocations:
                m.start_date = m.allocations[0].week_start
                m.end_date = m.allocations[-1].week_start + timedelta(days=4)
                m.checkpoint_date = m.end_date + timedelta(days=EVAL_LAG_DAYS)
        self._refresh_risk(plan)

    @staticmethod
    def _refresh_risk(plan: Plan) -> None:
        finish = plan.planned_finish
        plan.at_risk = bool(plan.deadline and finish and finish > plan.deadline)

    def initial_schedule(self, plan: Plan, as_of: date) -> Plan:
        plan.start_week = next_monday(as_of)
        self._allocate(plan, plan.start_week)
        self.validate(plan)
        return plan

    # ---------------------------------------------------------------- validation
    def validate(self, plan: Plan) -> None:
        by_skill = {m.skill: m for m in plan.modules}
        for m in plan.modules:
            if m.start_date is None:
                raise ScheduleError(f"UNSCHEDULED:{m.module_id}")
            for pre in m.prerequisites:
                p = by_skill.get(pre)
                if p is not None and not p.end_date < m.start_date:
                    raise ScheduleError(f"PREREQUISITE_VIOLATION:{pre}->{m.skill}")
            if not m.checkpoint_date > m.end_date:
                raise ScheduleError(f"CHECKPOINT_BEFORE_END:{m.module_id}")

    # ---------------------------------------------------------------- plan-derived capacity facts
    @staticmethod
    def effective_week(plan: Plan, event: ScheduleEvent) -> date:
        """Events take effect from the Monday after they are received; the week they arrive in is
        treated as already delivered (frozen). Nothing before the plan's first week is touched."""
        return max(next_monday(event.received_on), plan.start_week)

    @staticmethod
    def steady_bandwidth(plan: Plan) -> float:
        """Permanent weekly bandwidth: base, replaced by the latest BANDWIDTH_CHANGE. Temporary crunch /
        leave windows live in the schedule itself, not in this number."""
        changes = [e.hours_per_week for e in plan.overrides if e.event_type == "BANDWIDTH_CHANGE"]
        return changes[-1] if changes else plan.base_bandwidth

    @staticmethod
    def hours_done_before(plan: Plan, week: date) -> float:
        return round(sum(a.hours for m in plan.modules for a in m.allocations if a.week_start < week), 2)

    # ---------------------------------------------------------------- events
    def handle_event(self, plan: Plan, event: ScheduleEvent) -> tuple[Plan, Optional[dict]]:
        """Return (new_plan_version, diff). Idempotent: an already-applied event returns (plan, None)."""
        if event.employee_id != plan.employee_id:
            raise ValueError("EVENT_EMPLOYEE_MISMATCH")
        if event.event_id in plan.applied_events:
            return plan, None
        new = copy.deepcopy(plan)
        new.parent_version, new.version = plan.version, plan.version + 1
        if event.event_type == "DEADLINE_SHIFT":
            new.deadline = event.new_deadline
        else:
            new.overrides.append(event)
        self._allocate(new, self.effective_week(plan, event))
        new.applied_events.append(event.event_id)
        new.status = "RECALCULATED_PENDING_REVIEW"
        self.validate(new)
        return new, self.diff(plan, new, event)

    def rollback(self, current: Plan, target: Plan) -> Plan:
        """New version that restores `target`'s schedule (history is kept, nothing is deleted)."""
        new = copy.deepcopy(target)
        new.version, new.parent_version = current.version + 1, current.version
        new.status = "ROLLED_BACK_PENDING_REVIEW"
        new.applied_events = list(current.applied_events)       # do not re-apply delivered events
        new.notes = target.notes + [f"ROLLBACK_TO_V{target.version}"]
        return new

    @staticmethod
    def diff(old: Plan, new: Plan, event: ScheduleEvent) -> dict:
        changes = []
        for mo, mn in zip(old.modules, new.modules):
            for fld in ("start_date", "end_date", "checkpoint_date"):
                a, b = getattr(mo, fld), getattr(mn, fld)
                if a != b:
                    changes.append({"module": mo.module_id, "skill": mo.skill, "field": fld,
                                    "old": str(a), "new": str(b), "shift_days": (b - a).days})
        fo, fn = old.planned_finish, new.planned_finish
        return {
            "employee_id": old.employee_id, "from_version": old.version, "to_version": new.version,
            "event": {"event_id": event.event_id, "event_type": event.event_type,
                      "effective_from": str(event.effective_from), "effective_to": str(event.effective_to),
                      "hours_per_week": event.hours_per_week, "new_deadline": str(event.new_deadline),
                      "received_on": str(event.received_on), "reason": event.reason},
            "changes": changes,
            "finish_old": str(fo), "finish_new": str(fn),
            "finish_shift_days": (fn - fo).days if fo and fn else 0,
            "deadline_old": str(old.deadline), "deadline_new": str(new.deadline),
            "at_risk_old": old.at_risk, "at_risk_new": new.at_risk,
        }
