from unittest import TestCase
from unittest.mock import patch

from langchain_core.documents import Document
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.runnables import RunnableLambda

from knowledgehub.rag import chain
from knowledgehub.rag.citations import cite_answer, records_consulted
from knowledgehub.schemas.documents import KnowledgeQueryResponse


class CitationTests(TestCase):
    def test_rag_response_maps_only_cited_passages(self):
        docs = [
            Document(page_content="Unrelated", metadata={"title": "Unused"}),
            Document(page_content="Photos required", metadata={
                "title": "Evidence guide", "document_id": "SOP-01", "page": 2,
            }),
            Document(page_content="Provide photos", metadata={
                "title": "Evidence guide", "document_id": "SOP-01", "page": 2,
            }),
        ]

        def model(prompt):
            self.assertIn("[D2] Evidence guide · SOP-01 · p. 3", prompt.to_string())
            return "Provide photos [D2]. Include damage photos [D3]."

        with patch.object(chain, "ChatGoogleGenerativeAI", return_value=RunnableLambda(model)), \
                patch.object(chain, "get_retriever") as retrieve, patch.object(chain, "Conversation") as chat:
            chat.return_value.history.return_value = []
            retrieve.return_value.invoke.return_value = docs
            result = chain.generate_answer("What evidence?", "test", "internal")
        response = KnowledgeQueryResponse(session_id="test", **result)
        self.assertEqual(response.citations[0].source_indices, [1, 2])
        self.assertEqual(response.answer.count("Evidence guide"), 1)
        self.assertNotIn("Unused", response.answer)
        self.assertIn("Provide photos [1]", response.answer)
        self.assertEqual(len(response.sources), 3)

    def test_no_fabricated_sources(self):
        self.assertEqual(cite_answer("Unknown [D99]", []), ("Unknown", []))
        self.assertEqual(cite_answer("Your name is abcd.", []), ("Your name is abcd.", []))

    def test_records_are_scoped_to_current_turn(self):
        messages = [
            HumanMessage(content="Check my claim"),
            AIMessage(content="", tool_calls=[
                {"name": "get_claim_details", "id": "call1", "args": {"claim_id": "CLM-1001"}}
            ]),
            ToolMessage(content='{"claim_id":"CLM-1001"}', tool_call_id="call1"),
        ]
        self.assertEqual(records_consulted(messages), ["`claims.json` · Claim CLM-1001"])
        self.assertEqual(records_consulted(messages + [HumanMessage(content="Hello")]), [])

    def test_indexed_filename_and_page_take_precedence_over_mirror(self):
        docs = [Document(page_content="Checklist", metadata={
            "source": r"data\raw\sops\SOP-001_new_claim_registration_checklist (1).pdf",
            "title": "New Claim Registration Checklist", "document_id": "SOP-001",
            "file_pdf": "rag_documents/sops/SOP-001_new_claim_registration_checklist.pdf",
            "version": "1.0", "page": 0, "page_label": "1", "total_pages": 1,
        })]
        text, _ = cite_answer("Checklist [D1]", docs)
        self.assertIn("New Claim Registration Checklist · `SOP-001_new_claim_registration_checklist (1).pdf`"
                      " · SOP-001 · v1.0 · p. 1 of 1", text)

    def test_unpaginated_sources_keep_distinct_database_records(self):
        docs = [Document(page_content=f"claim_id: CLM-{1001+i}", metadata={
            "source": "data/synthetic_db/claims.json", "record_index": i,
        }) for i in range(2)]
        docs.append(Document(page_content="Policy", metadata={"source_id": "policy.txt"}))
        text, citations = cite_answer("Records [D1][D2][D3]", docs)
        self.assertEqual(len(citations), 3)
        self.assertIn("`claims.json` · Record index 0 · `claim_id=CLM-1001`", text)
        self.assertIn("`policy.txt` · Unpaginated text", text)
        self.assertNotIn("p. 1", text)
