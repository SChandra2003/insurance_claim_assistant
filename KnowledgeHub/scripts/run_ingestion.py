from pathlib import Path

from knowledgehub.ingestion.loaders import load_document
from knowledgehub.ingestion.metadata import normalize_metadata


def main():

    data_folder = Path("data/raw")

    all_documents = []
    files_processed = 0
    errors = []

    # Find all files inside data/raw and its subfolders
    for file_path in data_folder.rglob("*"):

        if not file_path.is_file():
            continue

        try:
            # Load documents
            documents = load_document(file_path)

            # Normalize metadata
            documents = normalize_metadata(documents)

            all_documents.extend(documents)

            files_processed += 1

            print(f"\nLoaded: {file_path.name}")
            print(f"Document objects: {len(documents)}")

        except Exception as error:
            errors.append(f"{file_path.name}: {error}")

    # Print ingestion report
    print("\n===== INGESTION REPORT =====")

    print("Files processed:", files_processed)
    print("Total document objects:", len(all_documents))

    print("\nSources:")

    for source in sorted({
        doc.metadata["source_id"] for doc in all_documents
    }):
        print("-", source)

    print("\nErrors:", len(errors))

    for error in errors:
        print("-", error)


if __name__ == "__main__":
    main()