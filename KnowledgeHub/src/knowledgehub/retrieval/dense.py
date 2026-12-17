from knowledgehub.ingestion.indexer import load_vector_store


def get_retriever(k=4, source_type=None, access_level=None):

    vector_store = load_vector_store()

    search_kwargs = {"k": k,"score_threshold":0.8}

    # Build access filter
    if access_level == "shared":
        access_filter = {"access_level": "shared"}
    else:
        access_filter = {
            "access_level": {
                "$in": ["shared", access_level]
            }
        }

    # Combine with source filter when provided
    if source_type is not None:

        allowed_sources = [
            "policy",
            "sop",
            "historical_claim"
        ]

        if source_type not in allowed_sources:
            raise ValueError("Invalid source type")

        metadata_filter = {
            "$and": [
                {"source_type": source_type},
                access_filter
            ]
        }

    else:
        metadata_filter = access_filter

    search_kwargs["filter"] = metadata_filter

    retriever = vector_store.as_retriever(
        search_kwargs=search_kwargs,
        search_type="similarity_score_threshold"
    )

    return retriever
