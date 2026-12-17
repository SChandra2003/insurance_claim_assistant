from typing import Literal
from pydantic import BaseModel, Field

from knowledgehub.observability.tracing import llm_config
from knowledgehub.agents.tool_agent import llm


class PlanStep(BaseModel):
    action: Literal[
        "get_claim_details",
        "lookup_policy_coverage",
        "calculate_repair_estimate"
    ]
    reason: str


class Plan(BaseModel):
    steps: list[PlanStep] = Field(min_length=1, max_length=3)


planner = llm.with_structured_output(Plan)


def create_plan(question: str):

    prompt = f"""
    You are a motor insurance claims planner.

    Create a short plan to answer the user's request.

    Available actions:
    - get_claim_details
    - lookup_policy_coverage
    - calculate_repair_estimate

    Rules:
    1. Use only the available actions.
    2. Generate at most 3 steps.
    3. Include only necessary steps.
    4. Retrieve claim details before checking coverage
       if policy information is not already available.
    5. Do not execute tools.
    6. Do not invent claim or policy information.

    User request: {question}
    """

    plan = planner.invoke(prompt, config=llm_config())

    return plan