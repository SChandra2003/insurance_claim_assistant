from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI

from knowledgehub.observability.tracing import llm_config
from knowledgehub.retrieval.dense import get_retriever
from knowledgehub.rag.citations import cite_answer, document_label
from knowledgehub.rag.prompts import rag_prompt
from knowledgehub.memory.conversation import Conversation


def generate_answer(question, session_id, access_level,source_type=None):

    # Step 1: Try Gemini first, then Groq with the same prompt
    gemini = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        temperature=0,
        timeout=30,
        max_retries=1
    ).with_config(metadata={"provider": "Gemini"})
    groq = ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0,
        timeout=30,
        max_retries=0
    ).with_config(metadata={"provider": "Groq"})
    llm = gemini.with_fallbacks([groq])
    error = {
        "answer": "Both models are unavailable. Please try again later.",
        "search_question": question,
        "citations": [],
        "sources": []
    }

    # Step 2: Get conversation history
    chat = Conversation(session_id, "rag", access_level, source_type)
    history = chat.history()

    # Step 3: Contextualize the question
    contextualize_prompt = ChatPromptTemplate.from_template(
        """
        Given the conversation history and latest question,
        rewrite the latest question as a standalone question.

        Do not answer the question.

        Conversation history:
        {history}

        Latest question:
        {question}
        """
    )

    contextualize_chain = contextualize_prompt | llm | StrOutputParser()

    if history:
        try:
            search_question = contextualize_chain.invoke({
                "history": history,
                "question": question
            }, config=llm_config())
        except Exception:
            return error
    else:
        search_question = question

    # Step 4: Retrieve using contextualized question
    retriever = get_retriever(k=10, access_level=access_level, source_type=source_type)
    documents = retriever.invoke(search_question)

    # Step 5: Format retrieved documents
    context = "\n\n".join(
        f"[D{i}] {document_label(doc.metadata, doc.page_content)}\n"
        f"Content: {doc.page_content}"
        for i, doc in enumerate(documents, start=1)
    )

    # Step 6: Generate answer using original question
    chain = rag_prompt | llm.with_config(tags=["generation"]) | StrOutputParser()

    try:
        answer = chain.invoke({
            "history":history,
            "context": context,
            "question": question
        }, config=llm_config())
    except Exception:
        return error

    # Step 7: Save conversation history
    answer, citations = cite_answer(answer, documents)
    chat.append(question, answer)

    return {
        "answer": answer,
        "search_question": search_question,
        "citations": citations,
        "sources": [
            {
                "content": doc.page_content,
                "metadata": doc.metadata
            }
            for doc in documents
        ]
    }