# Day 32: Vector Store Configuration

## 1. Embedding Configuration

- Provider: Google Gemini
- Model: `gemini-embedding-001`
- Integration: `langchain-google-genai`
- Authentication: `GOOGLE_API_KEY` environment variable

Gemini embeddings convert document chunks into numerical vectors for semantic retrieval.

## 2. Vector Store Configuration

- Database: Chroma
- Integration: `langchain-chroma`
- Collection: `knowledgehub`
- Persistence directory: `storage/chroma_db`

Chroma stores document embeddings, original text, and metadata.

The collection can be reopened in subsequent Python sessions without regenerating stored document embeddings.

## 3. Chunking Configuration

- Strategy: `RecursiveCharacterTextSplitter`
- Chunk size: 500 characters
- Chunk overlap: 100 characters

This configuration was selected after comparing two recursive chunking configurations and semantic chunking.

## 4. Document Metadata

Each stored chunk retains available metadata, including:

- `source`: Original document path
- `source_id`: Source filename
- `page`: Zero-based page number, when available

This metadata enables source references in future RAG responses.

## 5. Retrieval Configuration

- Method: Similarity search
- Function: `similarity_search_with_score()`
- Number of results: `k=2`
- Output: Retrieved text, source, page, and distance

Lower distance generally indicates greater similarity for Chroma's default distance-based search.

## 6. Persistence Verification

The vector store is created using `create_vector_store()` and reopened using `load_vector_store()`.

The reopening process does not call `add_documents()`.

Verification status: Pending execution confirmation.

## 7. Conclusion

The KnowledgeHub ingestion pipeline uses Gemini embeddings and persistent Chroma storage.

The implementation is designed to be reused by future RAG and claims assessment workflows without rebuilding the ingestion functionality.