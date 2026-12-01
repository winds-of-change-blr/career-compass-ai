from src.monitoring import compute_drift


def row(run, gap, role="Data Engineer", ver="1.2"):
    return {"run_id": run, "jd_role": role, "jd_version": ver, "values": {"gap_score": gap}}


def test_no_baseline_is_reported_not_alerted():
    r = compute_drift([row("r2", 0.5)], "r2", 1, 0, [])
    assert r["alerts"] == [] and "NO_BASELINE" in r["metrics"]["note"]


def test_gap_score_shift_and_jd_version_drift_trigger():
    history = [row("r1", 0.2), row("r1", 0.3), row("r2", 0.8, ver="1.3"), row("r2", 0.7, ver="1.3")]
    types = {a["type"] for a in compute_drift(history, "r2", 2, 0, [])["alerts"]}
    assert {"GAP_SCORE_SHIFT", "JD_VERSION_DRIFT"} <= types


def test_quarantine_rate_and_recurring_slippage_trigger():
    diffs = [{"employee_id": "E1", "finish_shift_days": 14}, {"employee_id": "E1", "finish_shift_days": 7},
             {"employee_id": "E2", "finish_shift_days": 0}]
    types = {a["type"] for a in compute_drift([], "r1", 4, 2, diffs)["alerts"]}
    assert types == {"QUARANTINE_RATE_HIGH", "RECURRING_SCHEDULE_SLIPPAGE"}
