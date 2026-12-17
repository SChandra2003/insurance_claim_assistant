from uuid import UUID, uuid4
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class WorkflowRequest(BaseModel):
    run_id: UUID = Field(default_factory=uuid4, description="Reuse only to retry this request")


class ClaimAssessRequest(WorkflowRequest):
    claim_id: str = Field(..., min_length=1, description="Claim ID (e.g., CLM-001)")


class ClaimAssessResponse(BaseModel):
    claim_id: str
    claim_details: Dict[str, Any] = Field(default_factory=dict)
    coverage_result: Optional[Dict[str, Any]] = None
    repair_estimate: Optional[Dict[str, Any]] = None


class AgentChatRequest(WorkflowRequest):
    session_id: str = Field(default_factory=lambda: uuid4().hex, min_length=1, pattern=r"^\S+$", description="Reuse the returned ID for follow-up messages")
    message: str = Field(..., min_length=1, description="User message for the tool-enabled claims agent")


class AgentChatResponse(BaseModel):
    records_consulted: List[str] = Field(default_factory=list)
    session_id: str
    reply: str
    tool_calls_count: int = 0


class SupervisorRequest(WorkflowRequest):
    request: str = Field(..., min_length=1, description="Question for the multi-agent assessment coordinator")


class SupervisorResponse(BaseModel):
    selected_worker: str
    response: str


class PlanRequest(BaseModel):
    question: str = Field(..., min_length=1, description="User request to generate a bounded execution plan for")


class PlanStepOut(BaseModel):
    action: str
    reason: str


class PlanResponse(BaseModel):
    steps: List[PlanStepOut] = Field(default_factory=list)
