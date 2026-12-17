from src.knowledgehub.ingestion.loaders import load_document
from src.knowledgehub.ingestion.metadata import normalize_metadata
from src.knowledgehub.ingestion.chunking import chunk_documents
def main():

    # Load and normalize the same source document
    documents = load_document("data/raw/policies/policy.pdf")
    documents = normalize_metadata(documents)

    configurations = [
        {"chunk_size": 300, "chunk_overlap": 50},
        {"chunk_size": 500, "chunk_overlap": 100}
    ]

    for config in configurations:

        print("\n====================================")
        print("Configuration:", config)

        chunks = chunk_documents(
            documents,
            chunk_size=config["chunk_size"],
            chunk_overlap=config["chunk_overlap"]
        )

        lengths = [len(chunk.page_content) for chunk in chunks]

        print("Total chunks:", len(chunks))
        print("Average chunk length:", round(sum(lengths) / len(lengths), 2) if lengths else 0)

        print("\nChunk Details:")

        for i, chunk in enumerate(chunks):

            print(f"\nChunk {i + 1}")
            print("Length:", len(chunk.page_content))
            print("Start:", repr(chunk.page_content[:80]))
            print("End:", repr(chunk.page_content[-80:]))
            print("Metadata:", chunk.metadata)


if __name__ == "__main__":
    main()