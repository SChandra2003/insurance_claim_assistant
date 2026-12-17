import json
from pathlib import Path

from langchain_core.tools import tool


DATA_FILE = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "synthetic_db"
    / "rate_card.json"
)


@tool
def calculate_repair_estimate(
    damage_type: str,
    vehicle_type: str,
    severity: str
) -> dict:
    """Calculate a deterministic vehicle repair estimate."""

    with open(DATA_FILE, encoding="utf-8") as file:
        rate_card = json.load(file)

    damage_types = rate_card["damage_types"]
    labour_rates = rate_card["labour_rate_per_hour"]
    severity_multipliers = rate_card["severity_multiplier"]

    # Validate inputs
    if (
        damage_type not in damage_types
        or vehicle_type not in labour_rates
        or severity not in severity_multipliers
    ):
        return {"error": "VALIDATION_ERROR"}

    damage = damage_types[damage_type]

    # Calculate parts cost
    parts_cost = sum(damage["parts"].values())

    # Calculate labour cost
    labour_cost = (
        damage["labour_hours"]
        * labour_rates[vehicle_type]
    )

    # Apply severity multiplier
    subtotal = (
        parts_cost + labour_cost
    ) * severity_multipliers[severity]

    # Calculate tax
    tax = subtotal * rate_card["tax_rate"]

    total = round(subtotal + tax, 2)

    return {
        "damage_type": damage_type,
        "vehicle_type": vehicle_type,
        "severity": severity,
        "rate_card_id": rate_card["rate_card_id"],
        "currency": rate_card["currency"],
        "parts_cost": parts_cost,
        "labour_cost": labour_cost,
        "subtotal": round(subtotal, 2),
        "tax": round(tax, 2),
        "total": total
    }