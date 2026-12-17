from unittest.mock import patch

import pytest

from knowledgehub.agents import policy_specialist


def test_policy_request_and_result():
    state = {"request": "Will the insurer pay?", "session_id": "chat-1", "access_level": "shared"}
    sources = [{"content": "Coverage terms", "metadata": {"document_id": "POL-001"}}]

    with patch.object(policy_specialist, "generate_answer") as generate:
        generate.return_value = {"answer": "Requires review", "sources": sources, "search_question": "Coverage"}
        result = policy_specialist.policy_specialist(state)

    generate.assert_called_once_with(
        question=state["request"], session_id="chat-1", access_level="shared", source_type="policy"
    )
    assert result == {"policy_result": {"answer": "Requires review", "sources": sources}}


def test_policy_failure_reaches_workflow():
    state = {"request": "What is excluded?", "session_id": "chat-2", "access_level": "shared"}
    with patch.object(policy_specialist, "generate_answer", side_effect=TimeoutError("offline")):
        with pytest.raises(TimeoutError, match="offline"):
            policy_specialist.policy_specialist(state)
