from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from knowledgehub.workflows.agent_graph import app
from knowledgehub.agents.planner import create_plan
from knowledgehub.agents.tool_agent import run_agent


def run_test(question):

    print("\nQUESTION:", question)

    initial_state = {
        "request": question,
        "messages": [HumanMessage(content=question)],
        "action": "",
        "tool_results": [],
        "response": ""
    }

    result = app.invoke(initial_state)

    for message in result["messages"]:

        if isinstance(message, AIMessage):

            if message.tool_calls:
                for call in message.tool_calls:
                    print("\nTOOL CALLED:", call["name"])
                    print("ARGUMENTS:", call["args"])

            elif message.content:
                print("\nAGENT:", message.content)

        elif isinstance(message, ToolMessage):
            print("\nTOOL RESULT:", message.content)

    print("\nFINAL RESPONSE:", result["messages"][-1].content)


question = "Get claim details for CLM-1001 and check its policy coverage"

# plan = create_plan(question)

# print("\nGenerated Plan:")
# for step in plan.steps:
#     print(step.action, ":", step.reason)

# print("\nExecuting Request:")
# result = run_agent(question)

# print("\nFinal Answer:")
# print(result)

# if __name__ == "__main__":

#     run_test("What is motor insurance?")
#     run_test("Get claim details for CLM-999999.")
#     run_test("Get claim details for CLM-1001.")

#     run_test(
#         "Get claim details for CLM-1001 and check its policy coverage."
#     )


from knowledgehub.agents.planner import create_plan
from knowledgehub.agents.tool_agent import run_agent

question = "Get claim details for CLM-1001 and check its policy coverage"

from knowledgehub.agents.tool_agent import run_agent

# 1. One-tool request
print("\nTEST 1: One Tool")
print(run_agent("Get claim details for CLM-1001"))

# 2. Multi-step request
print("\nTEST 2: Multiple Tools")
print(run_agent(
    "Get claim details for CLM-1001 and check its policy coverage"
))

# 3. No-tool request
print("\nTEST 3: No Tool")
print(run_agent("What is motor insurance?"))

# 4. Step-limit request
print("\nTEST 4: Maximum Steps")
print(run_agent(
    "Get claim details for CLM-1001 and check its policy coverage",
    max_steps=1
))