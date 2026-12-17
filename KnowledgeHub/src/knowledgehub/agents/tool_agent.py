from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, ToolMessage,SystemMessage

from knowledgehub.observability.tracing import llm_config
from knowledgehub.tools.claims import get_claim_details
from knowledgehub.tools.policy import lookup_policy_coverage
from knowledgehub.tools.repair import calculate_repair_estimate
from dotenv import load_dotenv

load_dotenv()

tools = [
    get_claim_details,
    lookup_policy_coverage,
    calculate_repair_estimate
]

tool_map = {tool.name: tool for tool in tools}


llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    temperature=0
)

llm_with_tools = llm.bind_tools(tools)


def run_agent(question: str, max_steps: int = 5,plan=None):
    
    if plan is not None:
        steps = [step.action for step in plan.steps]

        question += (
            "\nFollow these planned actions in order: "
            + ", ".join(steps)
            + ". Do not execute additional tools."
        )
    messages = [
    SystemMessage(content="""
    You are a motor insurance claims assistant.

    Follow these rules strictly:

    1. Answer only what the user asks.
    2. Use the available tools whenever claim, policy,
       or repair information is required.
    3. Base claim-specific answers only on tool results.
    4. Never invent claim details, policy information,
       contact details, or monetary amounts.
    5. Never suggest next steps unless explicitly requested.
    6. Do not provide recommendations or additional advice.
    7. Do not add information beyond the user's question.
    8. Use INR (₹) for monetary amounts.
    9. Keep responses concise and factual.
    10. If information is unavailable, clearly say so.
    """),
    HumanMessage(content=question)
]
    for step in range(max_steps):

        print(f"\nStep {step + 1}")

        response = llm_with_tools.invoke(messages, config=llm_config())
        messages.append(response)

        # If Gemini does not request a tool, return its answer
        if not response.tool_calls:
            return response.content

        # Execute requested tools
        for tool_call in response.tool_calls:

            tool_name = tool_call["name"]
            tool_args = tool_call["args"]

            print("Tool selected:", tool_name)
            print("Arguments:", tool_args)

            if tool_name not in tool_map:
                result = {"error": "TOOL_NOT_FOUND"}
            else:
                try:
                    result = tool_map[tool_name].invoke(tool_args)
                except Exception as error:
                    result = {
                        "error": "TOOL_EXECUTION_ERROR",
                        "details": str(error)
                    }

            print("Tool result:", result)

            messages.append(
                ToolMessage(
                    content=str(result),
                    tool_call_id=tool_call["id"]
                )
            )

    return "Maximum agent steps reached."