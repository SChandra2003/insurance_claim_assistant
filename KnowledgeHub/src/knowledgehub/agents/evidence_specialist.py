from knowledgehub.rag.chain import generate_answer
from knowledgehub.workflows.state import AgentState


def evidence_specialist(state: AgentState):

    result = generate_answer(
        question=state["request"],
        session_id=f"{state['session_id']}_evidence",
        access_level=state["access_level"],
        source_type="sop"
    )

    return {
        "evidence_result": {
            "answer": result["answer"],
            "sources": result["sources"]
        }
    }