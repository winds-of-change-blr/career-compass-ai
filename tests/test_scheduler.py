import copy
from datetime import date

import pytest

from src.features import compute_features
from src.planner import Planner
from src.quality import validate
from src.scheduler import EventBus, ScheduleEngine, parse_event

AS_OF = date(2026, 11, 30)
ENGINE = ScheduleEngine()


@pytest.fixture
def alice(load, registry, catalogue):
    rec = validate(load("case1_new_hire.json"), registry, AS_OF).record
    return Planner(catalogue, ENGINE).build(rec, compute_features(rec, catalogue, AS_OF), AS_OF)


@pytest.fixture
def charlie(load, registry, catalogue):
    rec = validate(load("case3_poc_shift.json"), registry, AS_OF).record
    return Planner(catalogue, ENGINE).build(rec, compute_features(rec, catalogue, AS_OF), AS_OF)


def ev(**kw):
    base = dict(event_id="E1", employee_id="CASE-001", event_type="WORK_CRUNCH", received_on="2026-12-10",
                effective_from="2026-12-14", effective_to="2026-12-27", hours_per_week=1.5)
    return parse_event({**base, **kw})


def test_initial_schedule_is_hours_based(alice):
    aws = alice.modules[0]
    assert aws.hours == 16 and [a.hours for a in aws.allocations] == [6, 6, 4]
    assert str(aws.start_date) == "2026-12-07" and str(aws.end_date) == "2026-12-25"
    ENGINE.validate(alice)


def test_crunch_cuts_bandwidth_to_1_5_hours_and_shifts_dates(alice):
    new, diff = ENGINE.handle_event(alice, ev())
    aws = new.modules[0]
    assert [(str(a.week_start), a.hours) for a in aws.allocations][:4] == [
        ("2026-12-07", 6), ("2026-12-14", 1.5), ("2026-12-21", 1.5), ("2026-12-28", 6)]
    assert new.version == 2 and new.parent_version == 1 and new.status == "RECALCULATED_PENDING_REVIEW"
    assert diff["finish_shift_days"] == 14 and diff["from_version"] == 1 and diff["to_version"] == 2
    assert all(c["shift_days"] > 0 for c in diff["changes"])
    ENGINE.validate(new)


def test_old_version_is_never_mutated(alice):
    snapshot = copy.deepcopy(alice.to_dict())
    ENGINE.handle_event(alice, ev())
    assert alice.to_dict() == snapshot


def test_completed_weeks_are_frozen(alice):
    new, _ = ENGINE.handle_event(alice, ev())
    assert alice.modules[0].allocations[0] == new.modules[0].allocations[0]       # week of Dec 7 untouched


def test_weekly_allocation_never_exceeds_capacity(alice):
    new, _ = ENGINE.handle_event(alice, ev())
    for m in new.modules:
        for a in m.allocations:
            assert a.hours <= ENGINE.week_hours(new, a.week_start) + 1e-9


def test_leave_gives_zero_hours_in_leave_weeks(alice):
    new, _ = ENGINE.handle_event(alice, ev(event_type="LEAVE", effective_from="2026-12-14",
                                           effective_to="2026-12-25", hours_per_week=None))
    weeks = {str(a.week_start) for m in new.modules for a in m.allocations}
    assert "2026-12-14" not in weeks and "2026-12-21" not in weeks


def test_partial_week_leave_scales_hours(alice):
    new, _ = ENGINE.handle_event(alice, ev(event_type="LEAVE", effective_from="2026-12-16",
                                           effective_to="2026-12-17", hours_per_week=None))
    assert ENGINE.week_hours(new, date(2026, 12, 14)) == pytest.approx(6 * 3 / 5)


def test_event_is_idempotent(alice):
    new, _ = ENGINE.handle_event(alice, ev())
    again, diff = ENGINE.handle_event(new, ev())
    assert diff is None and again is new


def test_event_for_wrong_employee_is_rejected(alice):
    with pytest.raises(ValueError, match="EVENT_EMPLOYEE_MISMATCH"):
        ENGINE.handle_event(alice, ev(employee_id="CASE-999"))


def test_deadline_events_flip_at_risk_without_touching_dates(charlie):
    assert charlie.at_risk is False
    slow, d1 = ENGINE.handle_event(charlie, ev(event_id="E2", employee_id="CASE-003", event_type="BANDWIDTH_CHANGE",
                                               received_on="2026-12-09", effective_from="2026-12-14",
                                               effective_to=None, hours_per_week=4))
    assert slow.at_risk is True and d1["at_risk_new"] is True
    relaxed, d2 = ENGINE.handle_event(slow, ev(event_id="E3", employee_id="CASE-003", event_type="DEADLINE_SHIFT",
                                               received_on="2026-12-11", new_deadline="2027-01-15",
                                               effective_from=None, effective_to=None, hours_per_week=None))
    assert relaxed.at_risk is False and d2["finish_shift_days"] == 0 and d2["changes"] == []


def test_rollback_restores_schedule_as_a_new_version(alice):
    new, _ = ENGINE.handle_event(alice, ev())
    back = ENGINE.rollback(new, alice)
    assert back.version == 3 and back.parent_version == 2 and back.status == "ROLLED_BACK_PENDING_REVIEW"
    assert [m.end_date for m in back.modules] == [m.end_date for m in alice.modules]
    assert back.applied_events == ["E1"]                                    # delivered events are not re-applied


def test_extreme_disruption_cannot_break_prerequisites_or_loop_forever(alice):
    new, _ = ENGINE.handle_event(alice, ev(event_type="BANDWIDTH_CHANGE", effective_to=None, hours_per_week=0.5))
    ENGINE.validate(new)
    with pytest.raises(Exception, match="MODULE_NEVER_COMPLETES"):
        ENGINE.handle_event(new, ev(event_id="E9", event_type="LEAVE", effective_from="2026-12-14",
                                    effective_to="2030-12-31", hours_per_week=None))


@pytest.mark.parametrize("bad", [
    {"event_type": "TELEPORT"},
    {"hours_per_week": -1},
    {"effective_to": "2026-12-01"},
    {"received_on": "not-a-date"},
])
def test_invalid_events_are_rejected(bad):
    with pytest.raises(ValueError, match="INVALID_EVENT"):
        ev(**bad)


def test_missing_event_fields_rejected():
    with pytest.raises(ValueError, match="INVALID_EVENT"):
        parse_event({"event_id": "X"})


def test_event_bus_isolates_handler_failures():
    bus, seen, errors = EventBus(), [], []

    def handler(e):
        if e == "bad":
            raise RuntimeError("boom")
        seen.append(e)
    bus.subscribe(handler)
    for e in ("a", "bad", "b"):
        bus.publish(e)
    bus.drain(on_error=lambda e, exc: errors.append(e))
    assert seen == ["a", "b"] and errors == ["bad"]
