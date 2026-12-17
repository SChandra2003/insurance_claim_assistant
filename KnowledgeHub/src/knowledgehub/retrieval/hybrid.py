from langchain_classic.retrievers import EnsembleRetriever

from knowledgehub.retrieval.dense import get_retriever
from knowledgehub.retrieval.sparse import get_bm25_retriever


def get_hybrid_retriever(k=4):

    dense = get_retriever(k=k)
    sparse = get_bm25_retriever(k=k)

    hybrid = EnsembleRetriever(
        retrievers=[dense, sparse],
        weights=[0.5, 0.5], #equal weightage to both the retirevers
        c=60 # RRF smoothing constant
    )

    return hybrid


def hybrid_search(query, k=4):
    retriever = get_hybrid_retriever(k=k)
    return retriever.invoke(query)[:k]