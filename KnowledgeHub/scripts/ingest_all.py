from pathlib import Path

from knowledgehub.ingestion.loaders import load_document
from knowledgehub.ingestion.metadata import normalize_metadata
from knowledgehub.ingestion.chunking import chunk_documents
from knowledgehub.ingestion.indexer import create_vector_store


def main():

    data_folder = Path("data/raw")

    all_documents = []
    files_processed = 0

    # Find all PDF and TXT files
    files = sorted(
        file_path
        for file_path in data_folder.rglob("*")
        if file_path.is_file()
        and file_path.suffix.lower() in [".pdf", ".txt"]
    )

    if not files:
        print("No PDF or TXT documents found.")
        return

    # Load all documents
    for file_path in files:

        try:
            documents = load_document(file_path)
            documents = normalize_metadata(documents)

            all_documents.extend(documents)
            files_processed += 1

            print(f"Loaded: {file_path}")

        except Exception as error:
            print(f"Error loading {file_path}: {error}")

    if not all_documents:
        print("No documents were loaded successfully.")
        return
    
    if files_processed != len(files):
        print("Some documents failed to load. Indexing stopped.")
        return

    # Chunk all documents
    chunks = chunk_documents(
        all_documents,
        chunk_size=500,
        chunk_overlap=100
    )

    print("\nTotal chunks:", len(chunks))

    # Store chunks in persistent Chroma
    vector_store = create_vector_store(chunks)

    print("\n===== INGESTION COMPLETE =====")
    print("Files processed:", files_processed)
    print("Document objects:", len(all_documents))
    print("Chunks generated:", len(chunks))
    print("Total chunks in Chroma:", vector_store._collection.count())


if __name__ == "__main__":
    main()