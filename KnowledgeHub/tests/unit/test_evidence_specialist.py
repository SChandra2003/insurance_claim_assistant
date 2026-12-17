from unittest.mock import patch

import pytest

from knowledgehub.agents import evidence_specialist


def test_evidence_uses_sop_and_separate_session():
    state = {"request": "What must I submit?", "session_id": "chat-1", "access_level": "claims_officer"}
    sources = [{"content": "Photos required", "metadata": {"document_id": "SOP-001"}}]

    with patch.object(evidence_specialist, "generate_answer") as generate:
        generate.return_value = {"answer": "Submit photos", "sources": sources, "search_question": "Evidence"}
        result = evidence_specialist.evidence_specialist(state)

    generate.assert_called_once_with(
        question=state["request"], session_id="chat-1_evidence", access_level="claims_officer", source_type="sop"
    )
    assert result == {"evidence_result": {"answer": "Submit photos", "sources": sources}}


def test_evidence_failure_reaches_workflow():
    state = {"request": "What proof is needed?", "session_id": "chat-2", "access_level": "shared"}
    with patch.object(evidence_specialist, "generate_answer", side_effect=TimeoutError("offline")):
        with pytest.raises(TimeoutError, match="offline"):
            evidence_specialist.evidence_specialist(state)
