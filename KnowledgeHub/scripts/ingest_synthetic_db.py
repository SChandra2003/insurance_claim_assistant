import json
from pathlib import Path
from langchain_core.documents import Document

from knowledgehub.ingestion.chunking import chunk_documents
from knowledgehub.ingestion.indexer import create_vector_store


def load_synthetic_db_documents(db_dir: str = "data/synthetic_db") -> list[Document]:
    docs: list[Document] = []
    for json_file in sorted(Path(db_dir).glob("*.json")):
        with json_file.open("r", encoding="utf-8") as f:
            data = json.load(f)

        records = data if isinstance(data, list) else [
            {"id": k, **v} if isinstance(v, dict) else {"key": k, "value": v}
            for k, v in data.items()
        ]
        for idx, record in enumerate(records):
            text = "\n".join(f"{k}: {v}" for k, v in record.items())
            docs.append(
                Document(
                    page_content=text,
                    metadata={
                        "source": str(json_file).replace("\\", "/"),
                        "source_type": "synthetic_db",
                        "record_index": idx,
                        "access_level": "internal",
                    },
                )
            )
    return docs


if __name__ == "__main__":
    raw_docs = load_synthetic_db_documents()
    print(f"Loaded {len(raw_docs)} records from data/synthetic_db")
    chunks = chunk_documents(raw_docs)
    print(f"Created {len(chunks)} chunks. Indexing into ChromaDB...")
    create_vector_store(chunks)
    print("Done! synthetic_db indexed into storage/chroma_db.")
