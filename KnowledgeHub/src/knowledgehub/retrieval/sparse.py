from langchain_community.retrievers import BM25Retriever
from langchain_core.documents import Document

from knowledgehub.ingestion.indexer import load_vector_store


def get_bm25_retriever(k=4, access_level=None):

    allowed_levels = [
        "shared",
        "claims_officer",
        "claims_reviewer"
    ]

    if access_level not in allowed_levels:
        raise ValueError("A valid access level is required")

    vector_store = load_vector_store()

    data = vector_store.get(
        include=["documents", "metadatas"]
    )

    documents = []

    for text, metadata in zip(
        data["documents"],
        data["metadatas"]
    ):

        metadata = metadata or {}

        document_access = metadata.get("access_level")

        # Shared documents are available to all valid roles
        if document_access == "shared" or document_access == access_level:

            documents.append(
                Document(
                    page_content=text,
                    metadata=metadata
                )
            )

    if not documents:
        raise ValueError("No accessible documents found")

    retriever = BM25Retriever.from_documents(
        documents,
        k=k,
        preprocess_func=lambda text: text.lower().split()
    )

    return retriever