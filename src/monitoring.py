"""Drift and continual-learning triggers computed from warehouse history (OLAP)."""
from __future__ import annotations

from collections import Counter, defaultdict
from statistics import mean
from typing import Optional

GAP_SHIFT_THRESHOLD = 0.20
QUARANTINE_RATE_THRESHOLD = 0.25
SLIPPAGE_EVENTS_THRESHOLD = 2
SLIPPAGE_DAYS_THRESHOLD = 28


def compute_drift(history: list[dict], run_id: str, total_records: int,
                  quarantined: int, diffs: list[dict]) -> dict:
    current = [r for r in history if r.get("run_id") == run_id]
    baseline = [r for r in history if r.get("run_id") != run_id]
    alerts: list[dict] = []
    metrics: dict = {"quarantine_rate": round(quarantined / total_records, 3) if total_records else 0.0,
                     "baseline_rows": len(baseline), "current_rows": len(current)}

    if metrics["quarantine_rate"] > QUARANTINE_RATE_THRESHOLD:
        alerts.append({"type": "QUARANTINE_RATE_HIGH", "value": metrics["quarantine_rate"],
                       "action": "Review upstream source quality and gate rules"})

    if current and baseline:
        cur, base = mean(r["values"]["gap_score"] for r in current), mean(r["values"]["gap_score"] for r in baseline)
        metrics["gap_score_mean"] = {"current": round(cur, 3), "baseline": round(base, 3)}
        if abs(cur - base) > GAP_SHIFT_THRESHOLD:
            alerts.append({"type": "GAP_SCORE_SHIFT", "value": round(cur - base, 3),
                           "action": "Skills/JDs may have moved: refresh catalogue and review scoring rules"})
        seen: dict[str, set] = defaultdict(set)
        for r in baseline:
            seen[r.get("jd_role")].add(r.get("jd_version"))
        for r in current:
            role, ver = r.get("jd_role"), r.get("jd_version")
            if role in seen and ver not in seen[role]:
                alerts.append({"type": "JD_VERSION_DRIFT", "role": role, "version": ver,
                               "action": "Re-index JD in vector store; regenerate affected plans"})
    else:
        metrics["note"] = "NO_BASELINE: drift comparisons start once a prior run exists"

    slipped = [d for d in diffs if d["finish_shift_days"] > 0]       # deadline-only changes are not slippage
    per_emp = Counter(d["employee_id"] for d in slipped)
    shift: dict[str, int] = defaultdict(int)
    for d in slipped:
        shift[d["employee_id"]] += d["finish_shift_days"]
    metrics["reschedules_per_employee"] = dict(per_emp)
    for emp, n in per_emp.items():
        if n >= SLIPPAGE_EVENTS_THRESHOLD or shift[emp] > SLIPPAGE_DAYS_THRESHOLD:
            alerts.append({"type": "RECURRING_SCHEDULE_SLIPPAGE", "employee_id": emp,
                           "events": n, "finish_slip_days": shift[emp],
                           "action": "Review workload planning; consider a lighter plan or longer horizon"})
    return {"run_id": run_id, "metrics": metrics, "alerts": alerts}
