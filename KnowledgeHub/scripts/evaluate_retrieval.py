import json

from knowledgehub.retrieval.hybrid import get_hybrid_retriever


def main():

    with open("data/evaluation/rag_golden_questions.json") as file:
        questions = json.load(file)

    retriever = get_hybrid_retriever(k=4)

    total_recall = 0
    total_mrr = 0
    count = 0

    for item in questions:

        # Unanswerable questions are evaluated separately
        if item.get("unanswerable", False):
            continue

        query = item["question"]
        expected = item["expected_sources"]

        documents = retriever.invoke(query)[:4]

        retrieved = [
            doc.metadata.get("source_id", "").split("_")[0]
            for doc in documents
        ]

        # Recall@4
        relevant_found = len(set(expected) & set(retrieved))
        recall = relevant_found / len(expected)

        # Reciprocal Rank
        reciprocal_rank = 0

        for rank, source in enumerate(retrieved, start=1):
            if source in expected:
                reciprocal_rank = 1 / rank
                break

        total_recall += recall
        total_mrr += reciprocal_rank
        count += 1

        print(f"{item['id']}: Recall={recall:.2f}, RR={reciprocal_rank:.2f}")

    print("\nFINAL RESULTS")
    print(f"Recall@4: {total_recall / count:.3f}")
    print(f"MRR@4: {total_mrr / count:.3f}")


if __name__ == "__main__":
    main()
