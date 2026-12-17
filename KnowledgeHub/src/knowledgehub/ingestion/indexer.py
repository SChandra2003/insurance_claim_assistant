from dotenv import load_dotenv

from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma


load_dotenv()

import time


def create_vector_store(chunks):

    embeddings = GoogleGenerativeAIEmbeddings(
        model="gemini-embedding-001"
    )

    vector_store = Chroma(
        collection_name="knowledgehub",
        embedding_function=embeddings,
        persist_directory="storage/chroma_db"
    )

    batch_size = 20

    for i in range(0, len(chunks), batch_size):

        batch = chunks[i:i + batch_size]

        vector_store.add_documents(batch)

        print(f"Stored {min(i + batch_size, len(chunks))}/{len(chunks)} chunks")

        # Wait between batches to reduce API rate-limit errors
        if i + batch_size < len(chunks):
            time.sleep(15)

    return vector_store

    
def load_vector_store():

    embeddings = GoogleGenerativeAIEmbeddings(
        model="gemini-embedding-001"
    )

    vector_store = Chroma(
        collection_name="knowledgehub",
        embedding_function=embeddings,
        persist_directory="storage/chroma_db"
    )

    return vector_store