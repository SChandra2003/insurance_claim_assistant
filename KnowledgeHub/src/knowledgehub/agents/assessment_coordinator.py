from knowledgehub.workflows.checkpoints import DurableWorkflow, TRANSIENT_RETRY
from langgraph.graph import StateGraph, START, END

from knowledgehub.agents.tool_agent import llm
from knowledgehub.observability.tracing import llm_config
from knowledgehub.workflows.state import AgentState
from knowledgehub.agents.policy_specialist import policy_specialist
from knowledgehub.agents.evidence_specialist import evidence_specialist


def supervisor(state: AgentState):

    instructions = """
    Choose the specialist based on what the user wants to know.
    policy: Decide what insurance pays for, including eligibility, limits and exclusions.
    evidence: Determine what the user must submit or prove to support a claim.
    both: The user needs both assessments.
    If the intent is unclear, choose policy.
    Return only one word: policy, evidence or both. Do not answer the request.
    """
    response = llm.invoke([
        ("system", instructions),
        ("human", state["request"]),
    ], config=llm_config())

    worker = response.text.strip().lower()
    if worker not in ("policy", "evidence", "both"):
        worker = "policy"

    return {"selected_worker": worker}


def route_worker(state: AgentState):
    return state["selected_worker"]


def merge_results(state: AgentState):

    worker = state["selected_worker"]

    if worker == "policy":
        response = state["policy_result"]["answer"]

    elif worker == "evidence":
        response = state["evidence_result"]["answer"]

    else:
        response = (
            "Policy Assessment:\n"
            + state["policy_result"]["answer"]
            + "\n\nEvidence Assessment:\n"
            + state["evidence_result"]["answer"]
        )

    return {"response": response}


builder = StateGraph(AgentState)

builder.add_node("supervisor", supervisor, retry_policy=TRANSIENT_RETRY)
builder.add_node("policy_specialist", policy_specialist, retry_policy=TRANSIENT_RETRY)
builder.add_node("evidence_specialist", evidence_specialist, retry_policy=TRANSIENT_RETRY)
builder.add_node("merge_results", merge_results, retry_policy=TRANSIENT_RETRY)

builder.add_edge(START, "supervisor")

builder.add_conditional_edges(
    "supervisor",
    route_worker,
    {
        "policy": "policy_specialist",
        "evidence": "evidence_specialist",
        "both": "policy_specialist"
    }
)

builder.add_conditional_edges(
    "policy_specialist",
    lambda state: (
        "evidence_specialist"
        if state["selected_worker"] == "both"
        else "merge_results"
    ),
    {
        "evidence_specialist": "evidence_specialist",
        "merge_results": "merge_results"
    }
)

builder.add_edge("evidence_specialist", "merge_results")
builder.add_edge("merge_results", END)

supervisor_graph = DurableWorkflow(builder)
