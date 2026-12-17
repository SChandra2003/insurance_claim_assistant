from knowledgehub.workflows.checkpoints import DurableWorkflow, TRANSIENT_RETRY
from langgraph.graph import StateGraph, START, END

from knowledgehub.workflows.state import ClaimState
from knowledgehub.tools.claims import get_claim_details
from knowledgehub.tools.policy import lookup_policy_coverage
from knowledgehub.tools.repair import calculate_repair_estimate


def claim_lookup(state: ClaimState):
    print("Node: Claim Lookup")

    result = get_claim_details.invoke({
        "claim_id": state["claim_id"]
    })

    return {"claim_details": result}


def coverage_check(state: ClaimState):
    print("Node: Coverage Check")

    claim = state["claim_details"]

    result = lookup_policy_coverage.invoke({
        "policy_number": claim["policy_number"],
        "incident_date": claim["incident_date"],
        "damage_type": claim["damage_type"]
    })

    return {"coverage_result": result}


def repair_estimate(state: ClaimState):
    print("Node: Repair Estimate")

    claim = state["claim_details"]

    result = calculate_repair_estimate.invoke({
        "damage_type": claim["damage_type"],
        "vehicle_type": claim["vehicle_type"],
        "severity": claim["severity"]
    })

    return {"repair_estimate": result}


def route_claim(state: ClaimState):
    if "error" in state["claim_details"]:
        return "end"

    return "coverage"


def route_coverage(state: ClaimState):
    if state["coverage_result"].get("status") == "not_covered":
        return "end"

    return "repair"


builder = StateGraph(ClaimState)

builder.add_node("claim_lookup", claim_lookup, retry_policy=TRANSIENT_RETRY)
builder.add_node("coverage_check", coverage_check, retry_policy=TRANSIENT_RETRY)
builder.add_node("repair_estimate", repair_estimate, retry_policy=TRANSIENT_RETRY)

builder.add_edge(START, "claim_lookup")

builder.add_conditional_edges(
    "claim_lookup",
    route_claim,
    {
        "coverage": "coverage_check",
        "end": END
    }
)

builder.add_conditional_edges(
    "coverage_check",
    route_coverage,
    {
        "repair": "repair_estimate",
        "end": END
    }
)

builder.add_edge("repair_estimate", END)

claim_graph = DurableWorkflow(builder)