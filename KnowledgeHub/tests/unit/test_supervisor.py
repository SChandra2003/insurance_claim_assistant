from unittest.mock import patch

import pytest
from langchain_core.messages import AIMessage

from knowledgehub.agents import evidence_specialist, policy_specialist
from knowledgehub.workflows import checkpoints


@pytest.fixture
def coordinator(monkeypatch):
    # The shared model is initialized when the coordinator is imported.
    monkeypatch.setenv("GOOGLE_API_KEY", "test-only")
    from knowledgehub.agents import assessment_coordinator
    return assessment_coordinator


@pytest.mark.parametrize("reply, expected", [
    ("policy", "policy"),
    (" Evidence\n", "evidence"),
    ("BOTH", "both"),
    ("unknown", "policy"),
])
def test_supervisor_routes_model_decision(coordinator, reply, expected):
    state = {"request": "Can you help me with this accident?"}
    with patch.object(coordinator, "llm") as model:
        model.invoke.return_value = AIMessage(content=reply)
        result = coordinator.supervisor(state)

    assert model.invoke.call_args.args[0][-1] == ("human", state["request"])
    assert result == {"selected_worker": expected}
    assert coordinator.route_worker(result) == expected


@pytest.mark.parametrize("worker", ["policy", "evidence", "both"])
def test_supervisor_workflow(coordinator, worker, tmp_path, monkeypatch):
    monkeypatch.setattr(checkpoints, "DB_PATH", tmp_path / "checkpoints.db")
    state = {"request": "Help me with my claim", "session_id": "test", "access_level": "shared"}

    with patch.object(coordinator, "llm") as model, \
            patch.object(policy_specialist, "generate_answer") as policy, \
            patch.object(evidence_specialist, "generate_answer") as evidence:
        model.invoke.return_value = AIMessage(content=worker)
        policy.return_value = {"answer": "Review required", "sources": []}
        evidence.return_value = {"answer": "Submit photos", "sources": []}
        result = coordinator.supervisor_graph.invoke(state)

    assert result["selected_worker"] == worker
    assert policy.called == (worker in ("policy", "both"))
    assert evidence.called == (worker in ("evidence", "both"))
    if worker == "both":
        assert result["response"] == "Policy Assessment:\nReview required\n\nEvidence Assessment:\nSubmit photos"
    elif worker == "policy":
        assert result["response"] == "Review required"
    else:
        assert result["response"] == "Submit photos"
