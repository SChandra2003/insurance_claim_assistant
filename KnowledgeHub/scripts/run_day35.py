from knowledgehub.rag.chain import generate_answer
from knowledgehub.agents.tool_agent import run_agent
from knowledgehub.workflows.claim_graph import claim_graph


def main():

    # print("\n===== 1. RAG QUESTION =====")

    # result = generate_answer(
    #     question="What documents are required for an accident claim?",
    #     session_id="day35",
    #     access_level="employee"
    # )

    # print(result["answer"])
    # print("Sources:", result["sources"])

    print("\n===== 2. TOOL REQUEST =====")

    result = run_agent(
        "Get details for claim CLM-1004"
    )

    print(result)

    print("\n===== 3. NO TOOL REQUEST =====")

    result = run_agent(
        "What is an insurance deductible?"
    )

    print(result)

    print("\n===== 4. INVALID TOOL REQUEST =====")

    result = run_agent(
        "Get details for claim CLM-9999"
    )

    print(result)

    print("\n===== 5. LANGGRAPH WORKFLOW =====")

    result = claim_graph.invoke({
        "claim_id": "CLM-1004",
        "claim_details": {},
        "coverage_result": {},
        "repair_estimate": {}
    })

    print(result)


if __name__ == "__main__":
    main()