import pytest

from knowledgehub.tools.claims import get_claim_details
from knowledgehub.tools.policy import lookup_policy_coverage
from knowledgehub.tools.repair import calculate_repair_estimate


def test_claim_lookup():
    claim = get_claim_details.invoke({"claim_id": "CLM-1001"})
    assert claim["claim_id"] == "CLM-1001"
    assert claim["policy_number"] == "POLICY-5001"
    assert claim["damage_type"] == "windscreen"


def test_unknown_claim():
    result = get_claim_details.invoke({"claim_id": "CLM-9999"})
    assert result == {"error": "CLAIM_NOT_FOUND"}


@pytest.mark.parametrize("policy, date, damage, status, rule", [
    ("POLICY-5001", "2026-02-10", "windscreen", "needs_review", "OD-ACC-001"),
    ("POLICY-5001", "2025-12-31", "windscreen", "not_covered", "PERIOD-001"),
    ("POLICY-5002", "2026-02-10", "windscreen", "not_covered", "TP-OWN-001"),
    ("POLICY-5001", "2026-02-10", "engine_failure", "not_covered", "WEAR-001"),
    ("POLICY-5001", "invalid", "windscreen", "VALIDATION_ERROR", None),
    ("POLICY-9999", "2026-02-10", "windscreen", "POLICY_NOT_FOUND", None),
])
def test_coverage_rules(policy, date, damage, status, rule):
    result = lookup_policy_coverage.invoke({
        "policy_number": policy, "incident_date": date, "damage_type": damage
    })
    assert result["status"] == status
    assert result.get("rule_id") == rule


def test_repair_estimate():
    result = calculate_repair_estimate.invoke({
        "damage_type": "windscreen", "vehicle_type": "sedan", "severity": "minor"
    })
    assert result["currency"] == "INR"
    assert result["parts_cost"] == 9400
    assert result["labour_cost"] == 2000
    assert result["subtotal"] == 8550
    assert result["tax"] == 1539
    assert result["total"] == 10089


def test_invalid_damage_type():
    result = calculate_repair_estimate.invoke({
        "damage_type": "unknown", "vehicle_type": "sedan", "severity": "minor"
    })
    assert result == {"error": "VALIDATION_ERROR"}
