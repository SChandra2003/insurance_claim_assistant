from knowledgehub.ingestion.indexer import load_vector_store


def main():

    # Load existing Chroma database
    vector_store = load_vector_store()

    # User question
    question = "What documents are required to submit an accident claim?"

    # Perform similarity search
    results = vector_store.similarity_search_with_score(
        question,
        k=2
    )

    # Display retrieved documents
    for document, score in results:

        print("\nRetrieved Content:")
        print(document.page_content)

        print("\nSource:", document.metadata.get("source"))
        print("Page:", document.metadata.get("page"))
        print("Distance:", score)


if __name__ == "__main__":
    main()
