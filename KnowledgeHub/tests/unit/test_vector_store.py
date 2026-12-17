from unittest.mock import patch

import pytest
from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding

from knowledgehub.ingestion import indexer
from knowledgehub.retrieval import dense


def test_store_reload_and_filter_documents(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    documents = [
        Document(page_content="Public policy", metadata={"source_type": "policy", "access_level": "shared"}),
        Document(page_content="Private policy", metadata={"source_type": "policy", "access_level": "claims_officer"}),
        Document(page_content="Checklist", metadata={"source_type": "sop", "access_level": "shared"}),
    ]
    embeddings = DeterministicFakeEmbedding(size=16)
    with patch.object(indexer, "GoogleGenerativeAIEmbeddings", return_value=embeddings):
        indexer.create_vector_store(documents)
        public = dense.get_retriever(source_type="policy", access_level="shared")
        results = public.invoke("Private policy")
        assert [doc.page_content for doc in results] == ["Public policy"]

        officer = dense.get_retriever(source_type="policy", access_level="claims_officer")
        results = officer.invoke("policy")
        assert {doc.page_content for doc in results} == {"Public policy", "Private policy"}


def test_indexing_batches():
    documents = [Document(page_content=str(i)) for i in range(21)]
    with patch.object(indexer, "GoogleGenerativeAIEmbeddings"), patch.object(indexer, "Chroma") as chroma, \
            patch.object(indexer.time, "sleep") as sleep:
        store = indexer.create_vector_store(documents)
    assert store is chroma.return_value
    batches = store.add_documents.call_args_list
    assert len(batches) == 2
    assert batches[0].args[0] == documents[:20]
    assert batches[1].args[0] == documents[20:]
    sleep.assert_called_once_with(15)


def test_invalid_source_type():
    with patch.object(dense, "load_vector_store"):
        with pytest.raises(ValueError, match="Invalid source type"):
            dense.get_retriever(source_type="unknown", access_level="shared")
