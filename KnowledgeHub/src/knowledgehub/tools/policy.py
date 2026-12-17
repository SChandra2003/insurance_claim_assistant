import json
from pathlib import Path
from datetime import date

from langchain_core.tools import tool


DATA_DIR = Path(__file__).resolve().parents[3] / "data" / "synthetic_db"


@tool
def lookup_policy_coverage(
    policy_number: str,
    incident_date: str,
    damage_type: str
) -> dict:
    """Check motor insurance coverage using deterministic policy rules."""

    with open(DATA_DIR / "policies.json", encoding="utf-8") as file:
        policies = json.load(file)

   
    policy = next(
        (p for p in policies if p["policy_number"] == policy_number),
        None
    )

    if policy is None:
        return {"status": "POLICY_NOT_FOUND"}

    try:
        incident = date.fromisoformat(incident_date)
    except ValueError:
        return {"status": "VALIDATION_ERROR"}

    # Check policy period
    start = date.fromisoformat(policy["effective_date"])
    end = date.fromisoformat(policy["expiry_date"])

    if incident < start or incident > end:
        return {
            "status": "not_covered",
            "reason": "Incident is outside recorded policy period.",
            "rule_id": "PERIOD-001"
        }

    # Check cancellation
    cancellation = policy["cancelled_effective_date"]

    if cancellation and incident >= date.fromisoformat(cancellation):
        return {
            "status": "not_covered",
            "reason": "Policy was cancelled before the incident date.",
            "rule_id": "CANCEL-001"
        }

    # Check third-party-only policy
    if policy["policy_type"] == "third_party_only":
        return {
            "status": "not_covered",
            "reason": "Third-party-only wording excludes own-vehicle damage.",
            "rule_id": "TP-OWN-001"
        }

    # Check mechanical breakdown
    if damage_type in ["engine_failure", "wear_and_tear"]:
        return {
            "status": "not_covered",
            "reason": "Standalone mechanical breakdown is excluded.",
            "rule_id": "WEAR-001"
        }

    # Comprehensive policy requires assessment
    return {
        "status": "needs_review",
        "reason": "Potential coverage; further assessment required.",
        "rule_id": "OD-ACC-001",
        "policy_type": policy.get("policy_type"),
        "effective_date": policy["effective_date"],
        "expiry_date": policy["expiry_date"],
        "insured_declared_value": policy.get("insured_declared_value"),
        "deductible_inr": policy.get("deductible_inr"),
    }