from pathlib import Path

import pytest
from langchain_core.documents import Document

from knowledgehub.ingestion.chunking import chunk_documents
from knowledgehub.ingestion.loaders import load_document
from knowledgehub.ingestion.metadata import normalize_metadata


def test_load_text(tmp_path):
    file = tmp_path / "claim.txt"
    file.write_text("Repair cost ₹500", encoding="utf-8")
    documents = load_document(file)
    assert documents[0].page_content == "Repair cost ₹500"
    assert documents[0].metadata["source"] == str(file)


def test_load_pdf_and_normalize_metadata(monkeypatch):
    monkeypatch.chdir(Path(__file__).resolve().parents[2])
    file = Path("data/raw/policies/POL-002_third-party_only_motor_policy (1).pdf")
    documents = normalize_metadata(load_document(file))
    metadata = documents[0].metadata

    assert documents[0].page_content.strip()
    assert metadata["source_id"] == file.name
    assert metadata["page"] == 0
    assert metadata["document_id"] == "POL-002"
    assert metadata["source_type"] == "policy"


def test_unknown_document_metadata(monkeypatch):
    monkeypatch.chdir(Path(__file__).resolve().parents[2])
    document = Document(page_content="Test", metadata={"source": "unknown.pdf"})
    with pytest.raises(ValueError, match="Metadata not found"):
        normalize_metadata([document])


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_document(tmp_path / "missing.pdf")


def test_unsupported_file(tmp_path):
    file = tmp_path / "notes.csv"
    file.touch()
    with pytest.raises(ValueError, match="Unsupported file format"):
        load_document(file)


def test_chunks_preserve_overlap_and_metadata():
    document = Document(page_content="abcdefghij", metadata={"page": 2})
    chunks = chunk_documents([document], chunk_size=6, chunk_overlap=2)
    assert [chunk.page_content for chunk in chunks] == ["abcdef", "efghij"]
    assert all(chunk.metadata["page"] == 2 for chunk in chunks)
