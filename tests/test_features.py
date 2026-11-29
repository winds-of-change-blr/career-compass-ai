import dataclasses
import subprocess
import sys
from datetime import date

from conftest import DATA, ROOT
from src.features import FeatureStore, compute_features
from src.quality import validate
from src.storage import OLTPStore, WarehouseStore, Workspace

AS_OF = date(2026, 11, 30)


def _rec(load, registry, name):
    return validate(load(name), registry, AS_OF).record


def test_missing_skills_order_is_deterministic_across_hash_seeds():
    code = (
        "import json,sys;from datetime import date;from src.catalogue import Catalogue;"
        "from src.quality import validate;from src.features import compute_features;"
        f"reg=json.load(open(r'{DATA}/jd_registry.json'));raw=json.load(open(r'{DATA}/case1_new_hire.json'));"
        f"rec=validate(raw,reg,date(2026,11,30)).record;"
        f"print(compute_features(rec,Catalogue.load(r'{DATA}/catalogue.json'),date(2026,11,30)).values['missing_skills'])"
    )
    outs = {subprocess.run([sys.executable, "-c", code], cwd=ROOT, text=True, capture_output=True,
                           env={"PYTHONHASHSEED": str(seed), "PATH": ""}).stdout for seed in (1, 2, 3, 4)}
    assert outs == {"['AWS', 'Docker', 'Kubernetes']\n"}


def test_fitment_features_ignore_capacity_and_leave(load, registry, catalogue):
    rec = _rec(load, registry, "case1_new_hire.json")
    low = dataclasses.replace(rec, learning_bandwidth_hours=1.5, weekly_capacity_hours=20)
    a, b = compute_features(rec, catalogue, AS_OF).values, compute_features(low, catalogue, AS_OF).values
    fitment = ("missing_skills", "skill_gap_count", "gap_score", "skill_match_score",
               "improvement_severity", "unsaid_responsibility_count")
    assert all(a[k] == b[k] for k in fitment)                   # fairness: reduced hours never lowers fitment
    assert a["est_weeks_to_complete"] < b["est_weeks_to_complete"]   # ...it only affects scheduling


def test_track_specific_features(load, registry, catalogue):
    promo = compute_features(_rec(load, registry, "case2_promotion.json"), catalogue, AS_OF).values
    assert promo["promotion_readiness_gap"] == 0.775 and promo["stack_delta"] is None
    poc = compute_features(_rec(load, registry, "case3_poc_shift.json"), catalogue, AS_OF).values
    assert poc["stack_delta"] == 0.75 and 0 < poc["ramp_urgency"] < 1
    assert poc["promotion_readiness_gap"] is None


def test_online_offline_parity_and_skew_detection(load, registry, catalogue, tmp_path):
    ws = Workspace(tmp_path / "ws")
    store = FeatureStore(OLTPStore(ws), WarehouseStore(ws))
    rec = _rec(load, registry, "case1_new_hire.json")
    store.put(compute_features(rec, catalogue, AS_OF))
    assert store.check_skew(rec, catalogue) == []
    offline = store.get_offline_as_of(rec.employee_id, AS_OF)["values"]
    assert offline == store.get_online(rec.employee_id).values       # same row, same code path
    tampered = dataclasses.replace(store.get_online(rec.employee_id),
                                   values={**offline, "gap_score": 0.0})
    store.oltp.put_online_feature(tampered)
    assert store.check_skew(rec, catalogue) == ["gap_score"]


def test_point_in_time_reads_never_see_the_future(load, registry, catalogue, tmp_path):
    ws = Workspace(tmp_path / "ws")
    store = FeatureStore(OLTPStore(ws), WarehouseStore(ws))
    rec = _rec(load, registry, "case1_new_hire.json")
    store.put(compute_features(rec, catalogue, date(2026, 12, 1)))
    store.put(compute_features(dataclasses.replace(rec, learning_bandwidth_hours=3), catalogue, date(2026, 12, 10)))
    assert store.get_offline_as_of(rec.employee_id, date(2026, 12, 5))["values"]["weekly_learning_hours"] == 6.0
    assert store.get_offline_as_of(rec.employee_id, date(2026, 11, 1)) is None
    # a late-arriving OLDER row must not overwrite the newer online row
    store.put(compute_features(rec, catalogue, date(2026, 12, 2)))
    assert str(store.get_online(rec.employee_id).as_of) == "2026-12-10"
