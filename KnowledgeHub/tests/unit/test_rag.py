from unittest.mock import patch

import pytest
from fastapi import HTTPException
from langchain_core.documents import Document
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from knowledgehub.api.routes import knowledge
from knowledgehub.memory import conversation
from knowledgehub.rag import chain
from knowledgehub.schemas.documents import KnowledgeQueryRequest


def test_answer_with_document_and_citation(tmp_path, monkeypatch):
    monkeypatch.setattr(conversation, "DB_PATH", tmp_path / "history.db")
    document = Document(page_content="Submit photos", metadata={"source": "guide.pdf", "page": 0})
    model = FakeListChatModel(responses=["Photos are required [D1]."])

    with patch.object(chain, "ChatGoogleGenerativeAI", return_value=model), \
            patch.object(chain, "get_retriever") as retrieve:
        retrieve.return_value.invoke.return_value = [document]
        result = chain.generate_answer("What proof?", "chat", "shared", "sop")

    retrieve.assert_called_once_with(k=10, access_level="shared", source_type="sop")
    retrieve.return_value.invoke.assert_called_once_with("What proof?")
    assert result["search_question"] == "What proof?"
    assert result["sources"] == [{"content": "Submit photos", "metadata": document.metadata}]
    assert result["citations"][0]["source_indices"] == [0]
    assert "guide.pdf" in result["answer"]
    assert "p. 1" in result["answer"]


def test_follow_up_uses_history_and_rewritten_search(tmp_path, monkeypatch):
    monkeypatch.setattr(conversation, "DB_PATH", tmp_path / "history.db")
    chat = conversation.Conversation("chat", "rag", "shared")
    chat.append("My name is Alex", "Hello Alex")
    model = FakeListChatModel(responses=["What name did the user give?", "Your name is Alex."])

    with patch.object(chain, "ChatGoogleGenerativeAI", return_value=model), \
            patch.object(chain, "get_retriever") as retrieve:
        retrieve.return_value.invoke.return_value = []
        result = chain.generate_answer("What is my name?", "chat", "shared")

    retrieve.return_value.invoke.assert_called_once_with("What name did the user give?")
    assert result["answer"] == "Your name is Alex."
    assert result["citations"] == []
    assert chat.history()[-1] == {"question": "What is my name?", "answer": result["answer"]}


def test_knowledge_endpoint_returns_session_and_answer():
    request = KnowledgeQueryRequest(question="What is covered?", session_id="abc", access_level="shared")
    with patch.object(knowledge, "generate_answer") as generate:
        generate.return_value = {"answer": "Unknown", "search_question": request.question, "sources": []}
        response = knowledge.ask_knowledge_hub(request)

    generate.assert_called_once_with(question=request.question, session_id="abc", access_level="shared", source_type=None)
    assert response.session_id == "abc"
    assert response.answer == "Unknown"
    assert response.sources == []


def test_knowledge_endpoint_handles_failure():
    request = KnowledgeQueryRequest(question="What is covered?")
    with patch.object(knowledge, "generate_answer", side_effect=RuntimeError("model offline")):
        with pytest.raises(HTTPException) as error:
            knowledge.ask_knowledge_hub(request)
    assert error.value.status_code == 500
    assert error.value.detail == "Failed to generate knowledge answer"
