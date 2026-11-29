import copy
from datetime import date

from src.quality import validate

AS_OF = date(2026, 11, 30)


def test_valid_cases_pass(load, registry):
    for name in ("case1_new_hire.json", "case2_promotion.json", "case3_poc_shift.json"):
        r = validate(load(name), registry, AS_OF)
        assert r.ok and not r.errors, (name, r.errors)


def test_case4_reports_every_defect_not_just_the_first(load, registry):
    r = validate(load("case4_malformed.json"), registry, AS_OF)
    assert not r.ok
    joined = " ".join(r.errors)
    for expected in ("MISSING_JD_VERSION", "CONTRADICTORY_CAPACITY", "CONFLICTING_FEEDBACK:spark",
                     "CONTRADICTS_CURRENT_SKILLS:python", "PII_IN_FREE_TEXT:interviewFeedback.gaps[1]:GOV_ID"):
        assert expected in joined
    assert "LEAKAGE_FIELD_DROPPED:postTrainingScore" in r.warnings


def test_structured_phone_is_masked_and_record_continues(load, registry):
    r = validate(load("case5_masked_fallback.json"), registry, AS_OF)
    assert r.ok
    assert r.record.pii_masked == ["PHONE"]
    assert "98765" not in str(r.record.to_dict())
    assert r.record.capacity_source == "DEFAULT_FALLBACK"          # missing schedule feed -> flagged fallback
    assert r.record.email_masked == "e***@example.com"


def test_missing_key_is_a_gate_failure_not_an_exception(load, registry):
    raw = load("case1_new_hire.json")
    del raw["email"]
    r = validate(raw, registry, AS_OF)
    assert not r.ok and "MISSING_FIELD:email" in r.errors


def test_outdated_and_unknown_jd(load, registry):
    raw = load("case2_promotion.json")
    raw["targetJD"]["version"] = "1.0"
    assert "JD_VERSION_OUTDATED:1.0->2.1" in validate(raw, registry, AS_OF).errors
    raw["targetJD"]["role"] = "Nonexistent Role"
    assert "UNKNOWN_JD_ROLE" in validate(raw, registry, AS_OF).errors


def test_future_and_stale_timestamps(load, registry):
    raw = load("case1_new_hire.json")
    raw["metadata"]["timestamp"] = "2027-02-01T00:00:00Z"
    assert "FUTURE_TIMESTAMP" in validate(raw, registry, AS_OF).errors
    raw["metadata"]["timestamp"] = "2026-01-01T00:00:00Z"
    assert "STALE_RECORD" in validate(raw, registry, AS_OF).errors


def test_leakage_fields_are_dropped_never_used(load, registry):
    raw = load("case1_new_hire.json")
    raw["promotionOutcome"] = "PROMOTED"
    r = validate(raw, registry, AS_OF)
    assert r.ok and "LEAKAGE_FIELD_DROPPED:promotionOutcome" in r.warnings
    assert "PROMOTED" not in str(r.record.to_dict())


def test_pii_in_any_free_text_field_quarantines(load, registry):
    raw = load("case1_new_hire.json")
    raw["week1UnsaidExpectations"].append("Call him on 98765 43210")
    r = validate(raw, registry, AS_OF)
    assert any(e.startswith("PII_IN_FREE_TEXT:week1UnsaidExpectations[2]:PHONE") for e in r.errors)


def test_numeric_validation_rejects_bools_and_negatives(load, registry):
    raw = load("case1_new_hire.json")
    raw["learningBandwidthHours"] = True
    assert "INVALID_NUMERIC:learningBandwidthHours" in validate(raw, registry, AS_OF).errors
    raw["learningBandwidthHours"] = -2
    assert "INVALID_NUMERIC:learningBandwidthHours" in validate(raw, registry, AS_OF).errors


def test_track_specific_inputs_required(load, registry):
    raw = load("case3_poc_shift.json")
    del raw["pocDeadline"]
    assert "MISSING_TRACK_INPUT:pocDeadline" in validate(raw, registry, AS_OF).errors
    raw = load("case2_promotion.json")
    raw["performanceData"]["lastAppraisalScore"] = 9
    assert "INVALID_APPRAISAL_SCORE" in validate(raw, registry, AS_OF).errors


def test_non_object_payload(registry):
    assert not validate(["not", "an", "object"], registry, AS_OF).ok


def test_input_is_not_mutated(load, registry):
    raw = load("case4_malformed.json")
    before = copy.deepcopy(raw)
    validate(raw, registry, AS_OF)
    assert raw == before
