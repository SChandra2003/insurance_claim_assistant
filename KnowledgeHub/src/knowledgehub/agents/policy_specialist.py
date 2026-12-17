from knowledgehub.rag.chain import generate_answer
from knowledgehub.workflows.state import AgentState


def policy_specialist(state: AgentState):

    question = state["request"]
    print("Question:", repr(state["request"]))
    print("Session:", repr(f"{state['session_id']}_policy"))
    print("Access:", repr(state["access_level"]))
    result = generate_answer(
        question=question,
        session_id=state["session_id"],
        access_level=state["access_level"],
        source_type="policy"
    )

    return {
        "policy_result": {
            "answer": result["answer"],
            "sources": result["sources"]
        }
    }