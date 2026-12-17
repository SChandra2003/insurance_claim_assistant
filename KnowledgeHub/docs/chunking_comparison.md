# Day 32: Chunking Strategy Comparison

## Objective

Compare recursive character chunking and semantic chunking for the KnowledgeHub document ingestion pipeline.

## Dataset

- Document: `data/raw/policies/policy.pdf`
- Document type: Motor insurance policy
- Embedding model: `gemini-embedding-001`

## Configurations

| Strategy | Chunk Size | Overlap |
|---|---|---|
| Recursive A | 300 | 50 |
| Recursive B | 500 | 100 |
| Semantic | Dynamic | Determined by semantic boundaries |

## Results

Record the actual output after running the comparison scripts.

Metric	    Recursive A	Recursive B	Semantic
Chunk size	    300	    500         Dynamic
Overlap	        50	    100         Dynamic
Total chunks	3	     2            2
Average length	255	    380.5        364
Smallest chunk	198	     321         158
Largest chunk	300	     440         570
Metadata preserved	Yes	 Yes         Yes

## Observations

### Recursive Character Chunking

Smaller chunks can provide more focused retrieval results but may separate related information.

Larger chunks preserve more surrounding context but can include information unrelated to a specific query.

The best configuration depends on the document structure and retrieval requirements.

### Semantic Chunking

Semantic chunking uses embeddings to identify changes in meaning.

It does not require a fixed character-based chunk size.

However, it introduces embedding API calls during chunk creation.

## Conclusion

The final chunking configuration will be selected after comparing actual chunk counts, lengths, and boundaries.

The selected configuration will be reused for persistent Chroma indexing in Assignment 32.3.