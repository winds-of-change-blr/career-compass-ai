import json
import shutil
import pytest

from conftest import AS_OF, DATA
from src.orchestrator import Pipeline
from src.rbac import view_plan, view_record
from src.scheduler import ScheduleEngine


def test_end_to_end_counts_and_versions(run_pipeline):
    p, s = run_pipeline()
    assert s["records"] == 5 and s["planned"] == ["CASE-001", "CASE-002", "CASE-003", "CASE-005"]
    assert [q["id"] for q in s["quarantined"]] == ["CASE-004"]
    assert s["versions"] == {"CASE-001": [1, 2], "CASE-002": [1, 2], "CASE-003": [1, 2, 3], "CASE-005": [1]}
    assert all(e["status"] == "APPLIED" for e in s["events"])
    assert "CASE-005" in s["warnings"]                                  # passed with warnings, not silently


def test_every_plan_version_keeps_prerequisite_integrity(run_pipeline):
    p, _ = run_pipeline()
    engine = ScheduleEngine()
    for emp in p.oltp.employees_with_plans():
        for v in p.oltp.list_versions(emp):
            engine.validate(p.oltp.get_plan(emp, v))


def test_runs_are_reproducible(tmp_path):
    a = Pipeline(DATA, tmp_path / "a", AS_OF).run()
    b = Pipeline(DATA, tmp_path / "b", AS_OF).run()
    ma = json.loads((tmp_path / "a" / "runs" / f"{a['run_id']}.json").read_text())
    mb = json.loads((tmp_path / "b" / "runs" / f"{b['run_id']}.json").read_text())
    assert a["run_id"] == b["run_id"] and ma["plans"] == mb["plans"]


def test_audit_log_is_structured_and_covers_every_stage(run_pipeline):
    p, s = run_pipeline()
    entries = p.audit.read()
    assert {"ingestion", "quality_gates", "feature_store", "planning", "schedule_listener", "run"} <= {e["stage"] for e in entries}
    assert all({"ts", "run_id", "stage", "event", "level", "details"} <= e.keys() for e in entries)
    assert any(e["event"] == "QUARANTINED" and e["record_id"] == "CASE-004" for e in entries)
    assert all(e["run_id"] == s["run_id"] for e in entries)


def test_no_government_id_or_unmasked_phone_is_persisted_anywhere(run_pipeline):
    p, _ = run_pipeline()
    blob = "\n".join(f.read_text(errors="ignore") for f in p.ws.root.rglob("*")
                     if f.is_file() and f.suffix in {".json", ".jsonl", ".md"})
    assert "1234 5678 9012" not in blob                        # government IDs never persisted, even in Bronze
    silver = (p.ws.root / "silver" / "CASE-005.json").read_text()
    assert "98765" not in silver and "evan.r@example.com" not in silver
    assert "Diana" not in (p.ws.root / "quarantine" / "CASE-004.json").read_text()


def test_one_failing_stage_does_not_stop_the_batch(tmp_path):
    p = Pipeline(DATA, tmp_path / "ws", AS_OF)
    original = p.planner.build

    def boom(rec, row, as_of):
        if rec.employee_id == "CASE-002":
            raise RuntimeError("planner exploded")
        return original(rec, row, as_of)
    p.planner.build = boom
    s = p.run()
    assert "CASE-002" not in s["planned"] and {"CASE-001", "CASE-003", "CASE-005"} <= set(s["planned"])
    q = next(q for q in s["quarantined"] if q["id"] == "CASE-002")
    assert q["reasons"] == ["STAGE_FAILURE:planning:RuntimeError"]
    assert any(e["status"] == "FAILED" for e in s["events"])      # CASE-002's event has no plan -> dead-lettered


def test_transient_read_errors_are_retried_then_succeed(tmp_path):
    calls = {"n": 0}

    def flaky(path):
        if path.name.startswith("case1") and calls["n"] < 2:
            calls["n"] += 1
            raise OSError("share temporarily unavailable")
        return path.read_text(encoding="utf-8")
    s = Pipeline(DATA, tmp_path / "ws", AS_OF, reader=flaky, retry_delay=0).run()
    assert calls["n"] == 2 and "CASE-001" in s["planned"]


def test_persistent_read_errors_are_quarantined(tmp_path):
    def dead(path):
        raise OSError("gone")
    s = Pipeline(DATA, tmp_path / "ws", AS_OF, reader=dead, retry_delay=0).run()
    ingest = [q for q in s["quarantined"] if q["stage"] == "ingestion"]
    assert s["planned"] == [] and len(ingest) == 5
    assert all(q["reasons"] == ["STAGE_FAILURE:ingestion:OSError"] for q in ingest)


def test_bad_json_and_bad_events_are_quarantined_not_fatal(tmp_path):
    d = tmp_path / "data"
    shutil.copytree(DATA, d)
    (d / "case6_broken.json").write_text("{ not json")
    events = json.loads((d / "schedule_events.json").read_text())
    events += [{"event_id": "EVT-BAD", "employee_id": "CASE-001", "event_type": "TELEPORT", "received_on": "2026-12-01"},
               {"event_id": "EVT-GHOST", "employee_id": "CASE-404", "event_type": "LEAVE", "received_on": "2026-12-01",
                "effective_from": "2026-12-14", "effective_to": "2026-12-18"}]
    (d / "schedule_events.json").write_text(json.dumps(events))
    s = Pipeline(d, tmp_path / "ws", AS_OF).run()
    reasons = {q["id"]: q["reasons"] for q in s["quarantined"]}
    assert reasons["case6_broken"] == ["INVALID_JSON"]
    assert reasons["EVT-BAD"][0].startswith("INVALID_EVENT")
    assert reasons["EVT-GHOST"][0].startswith("EVENT_FAILURE:LookupError")
    assert {"CASE-001", "CASE-002", "CASE-003"} <= set(s["planned"])


def test_workspace_wipe_refuses_foreign_directories(tmp_path):
    foreign = tmp_path / "important"
    foreign.mkdir()
    (foreign / "thesis.docx").write_text("do not delete")
    with pytest.raises(ValueError, match="Refusing to wipe"):
        Pipeline(DATA, foreign, AS_OF)
    assert (foreign / "thesis.docx").exists()


def test_rbac_limits_what_each_role_sees(run_pipeline):
    p, _ = run_pipeline()
    rec = p.silver.read("CASE-001", "HR_ADMIN")
    assert "interview_gaps" in rec and "email_masked" in rec
    mgr = view_record(rec, "MANAGER")
    assert not {"interview_gaps", "interview_positives", "feedback_360", "appraisal_score", "email_masked"} & mgr.keys()
    assert set(view_record(rec, "SME_ASSESSOR")) == {"employee_id", "display_name", "target_jd", "current_skills"}
    plan = p.oltp.get_plan("CASE-001").to_dict()
    assert all(o["reason"] == "[restricted]" for o in view_plan(plan, "MANAGER")["overrides"])
    assert any(o["reason"] == "Q4 release freeze" for o in view_plan(plan, "L_AND_D_PARTNER")["overrides"])
    assert "overrides" not in view_plan(plan, "SME_ASSESSOR")
    with pytest.raises(PermissionError):
        view_record(rec, "INTERN")


def test_feature_registry_documents_every_computed_feature(run_pipeline):
    p, _ = run_pipeline()
    documented = {f["name"] for f in json.loads((p.ws.root / "outputs" / "feature_registry.json").read_text())}
    computed = set(p.features.get_online("CASE-001").values)
    assert computed <= documented
