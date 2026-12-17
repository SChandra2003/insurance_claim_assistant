from datetime import datetime, timezone
import json
from pathlib import Path
from fastapi import APIRouter, HTTPException
from langchain_core.messages import AIMessage, HumanMessage
from pydantic import Field

from knowledgehub.rag.citations import records_consulted
from knowledgehub.memory.conversation import Conversation
from knowledgehub.api import review_store
from knowledgehub.api.dependencies import log_audit_event
from knowledgehub.agents.assessment_coordinator import supervisor_graph
from knowledgehub.agents.planner import create_plan
from knowledgehub.schemas.claims import (
    WorkflowRequest,
    AgentChatRequest,
    AgentChatResponse,
    ClaimAssessRequest,
    ClaimAssessResponse,
    PlanRequest,
    PlanResponse,
    PlanStepOut,
    SupervisorRequest,
    SupervisorResponse,
)
from knowledgehub.tools.claims import get_claim_details
from knowledgehub.workflows.checkpoints import thread_key
from knowledgehub.workflows.agent_graph import app as agent_graph
from knowledgehub.workflows.claim_graph import claim_graph

router = APIRouter(prefix="/claims", tags=["Claims & Agents"])


@router.get("/list/all")
def list_synthetic_claims():
    claims_path = Path("data/synthetic_db/claims.json")
    if not claims_path.exists():
        return {"claims": []}
    with claims_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return {"claims": data if isinstance(data, list) else list(data.values())}


@router.post("/assess", response_model=ClaimAssessResponse)
def assess_claim(payload: ClaimAssessRequest):
    thread_id = thread_key("assess", payload.model_dump(mode="json"))
    try:
        state = claim_graph.invoke({"claim_id": payload.claim_id}, thread_id=thread_id)
        log_audit_event("claims.assess", f"claim_id={payload.claim_id}")
        return ClaimAssessResponse(
            claim_id=payload.claim_id,
            claim_details=state.get("claim_details", {}),
            coverage_result=state.get("coverage_result"),
            repair_estimate=state.get("repair_estimate"),
        )
    except Exception as exc:
        log_audit_event("claims.assess", str(exc), status="error")
        headers = {"X-Run-ID": str(payload.run_id)}
        raise HTTPException(status_code=500, detail=str(exc), headers=headers) from exc


@router.post("/agent", response_model=AgentChatResponse)
def chat_with_claims_agent(payload: AgentChatRequest):
    thread_id = thread_key("agent", payload.model_dump(mode="json"))
    try:
        chat = Conversation(payload.session_id, "claims")
        history = []
        for turn in chat.history():
            history.append(HumanMessage(content=turn["question"]))
            history.append(AIMessage(content=turn["answer"]))
        state = agent_graph.invoke({"messages": [*history, HumanMessage(content=payload.message)]}, thread_id=thread_id)
        messages = state.get("messages", [])
        raw_reply = messages[-1].content if messages else ""
        if isinstance(raw_reply, list):
            reply = "".join(
                block.get("text", "") if isinstance(block, dict) else str(block)
                for block in raw_reply
            )
        else:
            reply = str(raw_reply)
        tool_calls_count = sum(
            1 for m in messages if isinstance(m, AIMessage) and getattr(m, "tool_calls", None)
        )
        chat.append(payload.message, reply, thread_id=thread_id)
        log_audit_event("claims.agent", f"tools={tool_calls_count}")
        records = records_consulted(messages)
        if records:
            reply += "\n\n**Records consulted**\n\n" + "\n".join(f"- {record}" for record in records)
        return AgentChatResponse(
            session_id=payload.session_id, reply=reply, tool_calls_count=tool_calls_count,
            records_consulted=records,
        )
    except Exception as exc:
        log_audit_event("claims.agent", str(exc), status="error")
        headers = {"X-Run-ID": str(payload.run_id), "X-Session-ID": payload.session_id}
        raise HTTPException(status_code=500, detail=str(exc), headers=headers) from exc


@router.post("/supervisor", response_model=SupervisorResponse)
def run_supervisor_assessment(payload: SupervisorRequest):
    thread_id = thread_key("supervisor", payload.model_dump(mode="json"))
    try:
        state = supervisor_graph.invoke({
            "request": payload.request,
            "session_id": thread_id,
            "access_level": "internal",
        }, thread_id=thread_id)
        log_audit_event(
            "claims.supervisor",
            f"worker={state.get('selected_worker')} req={payload.request[:50]}",
        )
        return SupervisorResponse(
            selected_worker=state.get("selected_worker", "unknown"),
            response=state.get("response", ""),
        )
    except Exception as exc:
        log_audit_event("claims.supervisor", str(exc), status="error")
        headers = {"X-Run-ID": str(payload.run_id)}
        raise HTTPException(status_code=500, detail=str(exc), headers=headers) from exc


@router.post("/plan", response_model=PlanResponse)
def plan_claim_request(payload: PlanRequest):
    try:
        plan = create_plan(payload.question)
        log_audit_event("claims.plan", f"steps={len(plan.steps)} q={payload.question[:50]}")
        return PlanResponse(
            steps=[PlanStepOut(action=s.action, reason=s.reason) for s in plan.steps]
        )
    except Exception as exc:
        log_audit_event("claims.plan", str(exc), status="error")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


class ClaimReimbursementRequest(WorkflowRequest):
    claim_id: str = Field(..., min_length=1)
    request: str = Field(..., min_length=1)


@router.post("/submit-request")
def submit_claim_for_approval(payload: ClaimReimbursementRequest):
    """Run supervisor delegation on a claim request and queue it for human reimbursement approval."""
    thread_id = thread_key("submit-request", payload.model_dump(mode="json"))
    try:
        state = supervisor_graph.invoke({
            "request": payload.request,
            "session_id": thread_id,
            "access_level": "internal",
        }, thread_id=thread_id)
        assessment = state.get("response", "")
        selected_worker = state.get("selected_worker", "unknown")

        review_id = f"REV-{thread_id[:16].upper()}"
        review = review_store.create_item({
            "review_id": review_id,
            "claim_id": payload.claim_id,
            "summary": assessment,
            "proposed_action": "reimburse_claim",
            "status": "pending",
            "reviewer_notes": None,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": None,
        })
        log_audit_event("claims.submit_request", f"claim={payload.claim_id} review={review_id} worker={selected_worker}")
        return {
            "review_id": review_id,
            "claim_id": payload.claim_id,
            "selected_worker": selected_worker,
            "assessment": assessment,
            "approval_status": review["status"],
        }
    except Exception as exc:
        log_audit_event("claims.submit_request", str(exc), status="error")
        headers = {"X-Run-ID": str(payload.run_id)}
        raise HTTPException(status_code=500, detail=str(exc), headers=headers) from exc


@router.get("/{claim_id}")
def fetch_claim(claim_id: str):
    result = get_claim_details.invoke({"claim_id": claim_id})
    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    log_audit_event("claims.get", f"claim_id={claim_id}")
    return result
