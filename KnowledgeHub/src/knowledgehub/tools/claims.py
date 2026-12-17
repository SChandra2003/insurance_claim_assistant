import json
from pathlib import Path
from langchain_core.tools import tool


DATA_FILE = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "synthetic_db"
    / "claims.json"
)


@tool
def get_claim_details(claim_id: str) -> dict:
    """Retrieve claim details using a claim ID."""

    with open(DATA_FILE, "r", encoding="utf-8") as file:
        claims = json.load(file)

    for claim in claims:
        if claim["claim_id"] == claim_id:
            return claim

    return {"error": "CLAIM_NOT_FOUND"}