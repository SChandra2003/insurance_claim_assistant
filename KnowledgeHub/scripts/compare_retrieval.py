from knowledgehub.retrieval.dense import get_retriever
from knowledgehub.retrieval.sparse import get_bm25_retriever
from knowledgehub.retrieval.hybrid import get_hybrid_retriever


def main():

    dense = get_retriever(k=4)
    sparse = get_bm25_retriever(k=4)
    hybrid = get_hybrid_retriever(k=4)

    queries = [
        "POL-001",
        "What evidence should I submit after my vehicle gets damaged in an accident?"
    ]

    for query in queries:

        print(f"\nQUERY: {query}")

        retrievers = {
            "Dense": dense,
            "BM25": sparse,
            "Hybrid": hybrid
        }

        for name, retriever in retrievers.items():

            print(f"\n{name} Retrieval:")

            documents = retriever.invoke(query)[:4]

            for rank, doc in enumerate(documents, start=1):

                print(
                    f"{rank}. "
                    f"{doc.metadata.get('source_id', 'Unknown')}"
                )

            print("--------------------")


if __name__ == "__main__":
    main()