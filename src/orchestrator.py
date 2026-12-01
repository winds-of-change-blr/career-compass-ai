"""End-to-end orchestration:
Ingestion -> Quality gates -> Feature store -> Plan + rubric generation -> Schedule event listener.

Every stage runs through `_stage`, which times it, writes structured audit events and converts an
unexpected exception into a quarantine entry so one bad record never stops the batch.
"""
from __future__ import annotations

import dataclasses
import json
import time
from datetime import date
from pathlib import Path
from typing import Any, Callable, Optional

from .audit import AuditLog
from .catalogue import Catalogue
from .config import (DEFAULT_AS_OF, DEFAULT_DATA_DIR, DEFAULT_WORKSPACE, FEATURE_SET_VERSION,
                     INGEST_RETRY_ATTEMPTS, INGEST_RETRY_DELAY_S, PLANNER_VERSION, RULES_VERSION,
                     pseudonymise)
from .features import FEATURE_REGISTRY, FeatureStore, compute_features
from .models import EmployeeRecord, FeatureRow, Plan, ScheduleEvent, to_jsonable
from .monitoring import compute_drift
from .planner import Planner
from .quality import validate
from .scheduler import EventBus, ScheduleEngine, parse_event
from .storage import (BronzeStore, OLTPStore, QuarantineStore, SilverStore, VectorStore,
                      WarehouseStore, Workspace, _write_json)
from .utils import file_hash, stable_hash, with_retry


class Pipeline:
    def __init__(self, data_dir: Path = DEFAULT_DATA_DIR, workspace_dir: Path = DEFAULT_WORKSPACE,
                 as_of: date = DEFAULT_AS_OF, fresh: bool = True,
                 reader: Optional[Callable[[Path], str]] = None,
                 retry_delay: float = INGEST_RETRY_DELAY_S):
        self.data_dir, self.as_of, self.retry_delay = Path(data_dir), as_of, retry_delay
        self.reader = reader or (lambda p: Path(p).read_text(encoding="utf-8"))
        self.ws = Workspace(workspace_dir, fresh=fresh)

        self.catalogue = Catalogue.load(self.data_dir / "catalogue.json")
        self.jd_registry: dict = json.loads((self.data_dir / "jd_registry.json").read_text(encoding="utf-8"))
        self.sources = sorted(self.data_dir.glob("case*.json"))
        self.events_path = self.data_dir / "schedule_events.json"

        self.input_hashes = {p.name: file_hash(p) for p in self.sources}
        for extra in (self.events_path, self.data_dir / "catalogue.json", self.data_dir / "jd_registry.json"):
            if extra.exists():
                self.input_hashes[extra.name] = file_hash(extra)
        self.versions = {"rules": RULES_VERSION, "feature_set": FEATURE_SET_VERSION,
                         "planner": PLANNER_VERSION, "catalogue": self.catalogue.version}
        self.run_id = "run-" + stable_hash({"as_of": str(as_of), "inputs": self.input_hashes,
                                            "versions": self.versions, "catalogue": self.catalogue.hash})

        self.audit = AuditLog(self.ws.path("audit", "audit.jsonl"), self.run_id)
        self.bronze, self.silver = BronzeStore(self.ws), SilverStore(self.ws)
        self.quarantine, self.warehouse = QuarantineStore(self.ws), WarehouseStore(self.ws)
        self.oltp = OLTPStore(self.ws)
        self.features = FeatureStore(self.oltp, self.warehouse)
        self.vector = VectorStore()
        for key, text in self.catalogue.documents():
            self.vector.add(key, text)
        self.vector.save(self.ws.path("vector", "index.json"))
        self.engine = ScheduleEngine()
        self.planner = Planner(self.catalogue, self.engine, self.vector)
        self.summary: dict = {"run_id": self.run_id, "as_of": str(as_of), "records": 0, "planned": [],
                              "quarantined": [], "warnings": {}, "events": []}

    # ------------------------------------------------------------------ helpers
    def _stage(self, stage: str, record_id: str, fn: Callable, *args) -> tuple[bool, Any]:
        t0 = time.perf_counter()
        try:
            out = fn(*args)
        except Exception as exc:                                   # noqa: BLE001 - stage boundary
            self.audit.log(stage, "STAGE_FAILED", record_id, level="ERROR",
                           error=type(exc).__name__, message=str(exc)[:200])
            return False, exc
        self.audit.log(stage, "STAGE_OK", record_id, duration_ms=round((time.perf_counter() - t0) * 1000, 2))
        return True, out

    def _quarantine(self, record_id: str, raw: Any, reasons: list[str], stage: str) -> None:
        self.quarantine.write(record_id, raw, reasons, stage, self.run_id)
        self.audit.log(stage, "QUARANTINED", record_id, level="WARNING", reasons=reasons)
        self.summary["quarantined"].append({"id": record_id, "stage": stage, "reasons": reasons})

    def _read(self, path: Path) -> str:
        return with_retry(lambda: self.reader(path), attempts=INGEST_RETRY_ATTEMPTS,
                          delay=self.retry_delay, exceptions=(OSError,))

    # ------------------------------------------------------------------ per-record stages
    def _features(self, rec: EmployeeRecord) -> FeatureRow:
        row = compute_features(rec, self.catalogue, self.as_of)
        self.features.put(row, self._context(rec))
        skew = self.features.check_skew(rec, self.catalogue)
        if skew:
            raise RuntimeError(f"FEATURE_SKEW_DETECTED:{skew}")
        return row

    def _context(self, rec: EmployeeRecord) -> dict:
        return {"run_id": self.run_id, "jd_role": rec.target_jd.role, "jd_version": rec.target_jd.version,
                "track": rec.transition_type}

    def _plan(self, rec: EmployeeRecord, row: FeatureRow) -> Plan:
        plan = self.planner.build(rec, row, self.as_of)
        self.oltp.save_plan(plan)
        self._plan_fact(plan)
        return plan

    def _plan_fact(self, plan: Plan) -> None:
        self.warehouse.append("plan_facts", {
            "run_id": self.run_id, "employee_ref": pseudonymise(plan.employee_id), "track": plan.track,
            "plan_version": plan.version, "status": plan.status, "n_modules": len(plan.modules),
            "total_hours": sum(m.hours for m in plan.modules), "planned_finish": str(plan.planned_finish),
            "at_risk": plan.at_risk, "planner_version": plan.planner_version,
            "feature_set_version": plan.feature_set_version, "catalogue_version": plan.catalogue_version})

    def _process_source(self, path: Path) -> None:
        rid = path.stem
        self.summary["records"] += 1
        ok, text = self._stage("ingestion", rid, self._read, path)
        if not ok:
            self._quarantine(rid, {"source_file": path.name}, [f"STAGE_FAILURE:ingestion:{type(text).__name__}"], "ingestion")
            return
        try:
            raw = json.loads(text)
        except json.JSONDecodeError:
            self._quarantine(rid, {"source_file": path.name}, ["INVALID_JSON"], "ingestion")
            return
        meta = raw.get("metadata") if isinstance(raw, dict) else None
        source = meta.get("source", "UNKNOWN") if isinstance(meta, dict) else "UNKNOWN"
        if isinstance(raw, dict) and raw.get("id"):
            rid = str(raw["id"])
        self.bronze.write(source, rid, raw)
        self.audit.log("ingestion", "BRONZE_WRITTEN", rid, source=str(source), source_file=path.name)

        ok, gate = self._stage("quality_gates", rid, validate, raw, self.jd_registry, self.as_of)
        if not ok:
            self._quarantine(rid, raw, [f"STAGE_FAILURE:quality_gates:{type(gate).__name__}"], "quality_gates")
            return
        if not gate.ok:
            self._quarantine(rid, raw, gate.errors, "quality_gates")
            return
        if gate.warnings:
            self.summary["warnings"][rid] = gate.warnings
            self.audit.log("quality_gates", "PASSED_WITH_WARNINGS", rid, level="WARNING", warnings=gate.warnings)
        rec: EmployeeRecord = gate.record
        self.silver.write(rec)

        ok, row = self._stage("feature_store", rid, self._features, rec)
        if not ok:
            self._quarantine(rid, raw, [f"STAGE_FAILURE:feature_store:{type(row).__name__}"], "feature_store")
            return
        ok, plan = self._stage("planning", rid, self._plan, rec, row)
        if not ok:
            self._quarantine(rid, raw, [f"STAGE_FAILURE:planning:{type(plan).__name__}"], "planning")
            return
        self.summary["planned"].append(rid)

    # ------------------------------------------------------------------ event listener
    def _refresh_features(self, plan: Plan, ev: ScheduleEvent) -> None:
        """Re-derive capacity features from the new plan version (same code path => no skew)."""
        rec = self.silver.read_record(plan.employee_id)
        permanent_change = any(e.event_type == "BANDWIDTH_CHANGE" for e in plan.overrides)
        rec = dataclasses.replace(
            rec, learning_bandwidth_hours=self.engine.steady_bandwidth(plan), poc_deadline=plan.deadline,
            capacity_source="EVENT" if permanent_change else rec.capacity_source)
        done = self.engine.hours_done_before(plan, self.engine.effective_week(plan, ev))
        self.features.put(compute_features(rec, self.catalogue, ev.received_on, completed_hours=done),
                          self._context(rec))

    def _on_event(self, ev: ScheduleEvent) -> None:
        plan = self.oltp.get_plan(ev.employee_id)
        if plan is None:
            raise LookupError("NO_ACTIVE_PLAN")
        new, diff = self.engine.handle_event(plan, ev)
        if diff is None:
            self.audit.log("schedule_listener", "EVENT_DUPLICATE_IGNORED", ev.event_id)
            self.summary["events"].append({"event_id": ev.event_id, "status": "DUPLICATE_IGNORED"})
            return
        self.oltp.save_plan(new)
        self.oltp.save_diff(diff)
        self._plan_fact(new)
        self.warehouse.append("schedule_diffs", {
            "run_id": self.run_id, "employee_ref": pseudonymise(ev.employee_id), "event_type": ev.event_type,
            "from_version": diff["from_version"], "to_version": diff["to_version"],
            "finish_shift_days": diff["finish_shift_days"], "at_risk_new": diff["at_risk_new"]})
        self._refresh_features(new, ev)
        self.audit.log("schedule_listener", "EVENT_APPLIED", ev.event_id, employee=ev.employee_id,
                       event_type=ev.event_type, to_version=new.version,
                       finish_shift_days=diff["finish_shift_days"], at_risk=new.at_risk)
        self.summary["events"].append({"event_id": ev.event_id, "status": "APPLIED",
                                       "employee_id": ev.employee_id, "to_version": new.version})

    def _on_event_error(self, ev: ScheduleEvent, exc: Exception) -> None:
        self._quarantine(ev.event_id, to_jsonable(ev), [f"EVENT_FAILURE:{type(exc).__name__}:{exc}"], "schedule_listener")
        self.summary["events"].append({"event_id": ev.event_id, "status": "FAILED"})

    def _process_events(self) -> None:
        if not self.events_path.exists():
            return
        bus = EventBus()
        bus.subscribe(self._on_event)
        raw_events = json.loads(self.events_path.read_text(encoding="utf-8"))
        parsed: list[ScheduleEvent] = []
        for d in raw_events:
            try:
                parsed.append(parse_event(d))
            except ValueError as exc:
                eid = str(d.get("event_id", "UNKNOWN-EVENT")) if isinstance(d, dict) else "UNKNOWN-EVENT"
                self._quarantine(eid, d, [str(exc)], "schedule_listener")
                self.summary["events"].append({"event_id": eid, "status": "REJECTED"})
        for ev in sorted(parsed, key=lambda e: (e.received_on, e.event_id)):
            bus.publish(ev)
        bus.drain(on_error=self._on_event_error)

    # ------------------------------------------------------------------ outputs
    def _render_before_after(self) -> str:
        lines = ["# Plans before and after schedule disruption", "",
                 f"Run `{self.run_id}` (as of {self.as_of}). All plans are DRAFTS: a human reviewer must approve; "
                 "nothing here is an automatic promotion or probation decision.", ""]
        for emp in self.oltp.employees_with_plans():
            v1, last = self.oltp.get_plan(emp, 1), self.oltp.get_plan(emp)
            lines += [f"## {emp} - {v1.track}", "",
                      f"Version 1 -> {last.version}. Weekly learning bandwidth {v1.base_bandwidth}h. "
                      f"Deadline: {v1.deadline or 'none'}"
                      + (f" -> {last.deadline}" if last.deadline != v1.deadline else "")
                      + f". At risk: {v1.at_risk} -> {last.at_risk}.", ""]
            for d in self.oltp.get_diffs(emp):
                e = d["event"]
                if e["effective_from"] == "None":
                    window = f"new deadline {e['new_deadline']}"
                elif e["effective_to"] == "None":
                    window = f"from {e['effective_from']}, open-ended"
                else:
                    window = f"{e['effective_from']} to {e['effective_to']}"
                hrs = f", {e['hours_per_week']}h/week" if e["hours_per_week"] is not None else ""
                lines.append(f"- v{d['from_version']}->v{d['to_version']}: **{e['event_type']}** ({window}{hrs}); "
                             f"finish shifted {d['finish_shift_days']:+d} days; "
                             f"at risk {d['at_risk_old']} -> {d['at_risk_new']}.")
            lines += ["", "| Module | Hours | Needs first | v1 start -> end | Latest start -> end | Finish shift (days) | Pass / reviewer |",
                      "|---|---|---|---|---|---|---|"]
            for a, b in zip(v1.modules, last.modules):
                lines.append(f"| {a.skill} | {a.hours} | {', '.join(a.prerequisites) or '-'} | "
                             f"{a.start_date} -> {a.end_date} | {b.start_date} -> {b.end_date} | "
                             f"{(b.end_date - a.end_date).days:+d} | {a.rubric.pass_threshold}% / {a.rubric.reviewer_role} + {a.rubric.sme_group} |")
            lines.append("")
        return "\n".join(lines)

    def _write_outputs(self) -> dict:
        out = self.ws.path("outputs")
        (out / "before_after.md").write_text(self._render_before_after(), encoding="utf-8")
        _write_json(out / "timeline_diffs.json", self.oltp.get_diffs())
        _write_json(out / "feature_registry.json", [dataclasses.asdict(f) for f in FEATURE_REGISTRY])
        latest = {e: self.oltp.get_plan(e) for e in self.oltp.employees_with_plans()}
        for emp, plan in latest.items():
            _write_json(out / f"plan_{emp}.json", plan.to_dict())
        record_quarantines = [q for q in self.summary["quarantined"] if q["stage"] != "schedule_listener"]
        drift = compute_drift(self.warehouse.read("feature_history"), self.run_id,
                              self.summary["records"], len(record_quarantines), self.oltp.get_diffs())
        _write_json(self.ws.path("runs", f"{self.run_id}.json"), {
            "run_id": self.run_id, "as_of": str(self.as_of), "versions": self.versions,
            "input_hashes": self.input_hashes,
            "plans": {e: {"versions": self.oltp.list_versions(e),
                          "latest_plan_hash": stable_hash(p.to_dict())} for e, p in latest.items()},
            "quarantined": self.summary["quarantined"], "events": self.summary["events"],
            "drift": drift})
        self.summary["drift"] = drift
        return drift

    # ------------------------------------------------------------------ entry point
    def run(self) -> dict:
        self.audit.log("run", "RUN_STARTED", as_of=str(self.as_of), versions=self.versions, inputs=self.input_hashes)
        for path in self.sources:
            self._process_source(path)
        self._process_events()
        self._write_outputs()
        self.summary["versions"] = {e: self.oltp.list_versions(e) for e in self.oltp.employees_with_plans()}
        self.summary["workspace"] = str(self.ws.root)
        self.audit.log("run", "RUN_FINISHED", planned=len(self.summary["planned"]),
                       quarantined=len(self.summary["quarantined"]), alerts=len(self.summary["drift"]["alerts"]))
        return self.summary
