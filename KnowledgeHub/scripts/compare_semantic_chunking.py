from dotenv import load_dotenv

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_experimental.text_splitter import SemanticChunker

from src.knowledgehub.ingestion.loaders import load_document
from src.knowledgehub.ingestion.metadata import normalize_metadata
from src.knowledgehub.ingestion.chunking import chunk_documents


load_dotenv()


def main():

    # Load the same document
    documents = load_document("data/raw/policies/policy.pdf")
    documents = normalize_metadata(documents)

    # Initialize Gemini embeddings
    embeddings = GoogleGenerativeAIEmbeddings(
        model="gemini-embedding-001"
    )

    # Recursive chunking
    recursive_chunks = chunk_documents(
        documents,
        chunk_size=500,
        chunk_overlap=100
    )

    # Semantic chunking
    semantic_splitter = SemanticChunker(
        embeddings=embeddings
    )

    semantic_chunks = semantic_splitter.split_documents(documents)

    print("\n===== CHUNKING COMPARISON =====")

    print("Recursive chunks:", len(recursive_chunks))
    print("Semantic chunks:", len(semantic_chunks))

    print("\n===== SEMANTIC CHUNK DETAILS =====")

    for i, chunk in enumerate(semantic_chunks):

        print(f"\nChunk {i + 1}")
        print("Length:", len(chunk.page_content))
        print("Start:", repr(chunk.page_content[:100]))
        print("End:", repr(chunk.page_content[-100:]))
        print("Metadata:", chunk.metadata)


if __name__ == "__main__":
    main()
