from typing import TypedDict, Annotated
from operator import add
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage

class ClaimState(TypedDict):
    claim_id: str
    claim_details: dict
    coverage_result: dict
    repair_estimate: dict

class AgentState(TypedDict):
    request: str
    messages: Annotated[list[AnyMessage], add_messages]
    action: str
    tool_results: Annotated[list[str], add]
    response: str
    selected_worker: str
    policy_result: dict
    evidence_result: dict
    session_id: str
    access_level: str   