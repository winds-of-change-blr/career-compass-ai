import copy
import dataclasses
import json
from datetime import date

import pytest

from src.catalogue import Catalogue, CatalogueError
from src.features import compute_features
from src.planner import Planner
from src.quality import validate
from src.scheduler import ScheduleEngine
from src.storage import VectorStore

AS_OF = date(2026, 11, 30)


def _build(load, registry, catalogue, name, mutate=None, vector=None):
    raw = load(name)
    if mutate:
        mutate(raw)
    gate = validate(raw, registry, AS_OF)
    assert gate.ok, gate.errors
    row = compute_features(gate.record, catalogue, AS_OF)
    return Planner(catalogue, ScheduleEngine(), vector).build(gate.record, row, AS_OF)


def test_prerequisites_precede_dependents_whatever_the_jd_order(load, registry, catalogue):
    def shuffle(raw):
        raw["targetJD"]["requiredSkills"] = ["Kubernetes", "Docker", "AWS", "Java"]
        raw["interviewFeedback"]["gaps"] = ["No orchestration experience"]      # boosts Kubernetes priority
    plan = _build(load, registry, catalogue, "case1_new_hire.json", shuffle)
    order = [m.skill for m in plan.modules]
    assert order.index("Docker") < order.index("Kubernetes")
    k8s = next(m for m in plan.modules if m.skill == "Kubernetes")
    docker = next(m for m in plan.modules if m.skill == "Docker")
    assert docker.end_date < k8s.start_date and k8s.prerequisites == ["Docker"]


def test_missing_prerequisites_are_added_and_labelled(load, registry, catalogue):
    plan = _build(load, registry, catalogue, "case2_promotion.json")
    assert [m.skill for m in plan.modules] == ["System Design", "AWS", "Cloud Architecture", "Leadership"]
    aws = plan.modules[1]
    assert aws.added_as_prerequisite_of == "Cloud Architecture"
    assert set(plan.modules[2].prerequisites) == {"System Design", "AWS"}


def test_feedback_drives_priority_per_track(load, registry, catalogue):
    alice = _build(load, registry, catalogue, "case1_new_hire.json")
    assert [m.skill for m in alice.modules] == ["AWS", "Docker", "Kubernetes"]   # "Cloud"/"containerization" gaps first


def test_rubrics_are_tailored_per_track_and_need_human_signoff(load, registry, catalogue):
    plans = {n: _build(load, registry, catalogue, n) for n in
             ("case1_new_hire.json", "case2_promotion.json", "case3_poc_shift.json")}
    thresholds = {p.track: p.modules[0].rubric.pass_threshold for p in plans.values()}
    assert thresholds == {"NEW_HIRE_ONBOARDING": 70, "INTERNAL_PROMOTION": 80, "POC_SHIFT": 70}
    reviewers = {p.track: p.modules[0].rubric.reviewer_role for p in plans.values()}
    assert len(set(reviewers.values())) == 3
    for p in plans.values():
        assert p.status == "DRAFT_PENDING_REVIEW" and p.requires_human_approval and p.approval is None
        assert all(m.rubric.signoff_required and m.rubric.task for m in p.modules)
        assert all(m.checkpoint_date > m.end_date for m in p.modules)


def test_poc_modules_are_shortened_by_track_policy(load, registry, catalogue):
    poc = _build(load, registry, catalogue, "case3_poc_shift.json")
    assert {m.skill: m.hours for m in poc.modules} == {"Node.js": 9.0, "Express": 6.0, "MongoDB": 7.5}


def test_unknown_skill_falls_back_via_vector_store_and_is_noted(load, registry, catalogue):
    vs = VectorStore()
    for k, t in catalogue.documents():
        vs.add(k, t)

    def unknown(raw):
        raw["targetJD"]["requiredSkills"].append("Quantum Basketry")
    plan = _build(load, registry, catalogue, "case1_new_hire.json", unknown, vs)
    assert any(n.startswith("CATALOGUE_FALLBACK:Quantum Basketry") for n in plan.notes)
    assert "Quantum Basketry" in [m.skill for m in plan.modules]


def test_planning_is_deterministic(load, registry, catalogue):
    a = _build(load, registry, catalogue, "case2_promotion.json").to_dict()
    b = _build(load, registry, catalogue, "case2_promotion.json").to_dict()
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_catalogue_rejects_cycles_and_unknown_prerequisites():
    base = json.loads(open("data/catalogue.json").read())
    cyc = copy.deepcopy(base)
    next(m for m in cyc["modules"] if m["skill"] == "Docker")["prerequisites"] = ["Kubernetes"]
    with pytest.raises(CatalogueError, match="PREREQUISITE_CYCLE"):
        Catalogue(cyc)
    bad = copy.deepcopy(base)
    next(m for m in bad["modules"] if m["skill"] == "Docker")["prerequisites"] = ["Nope"]
    with pytest.raises(CatalogueError, match="UNKNOWN_PREREQUISITE"):
        Catalogue(bad)
