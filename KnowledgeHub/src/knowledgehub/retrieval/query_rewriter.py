import json
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from knowledgehub.observability.tracing import llm_config


load_dotenv()

CACHE_FILE = Path("storage/query_cache.json")


def rewrite_query(question):

    # Step 1: Load previously rewritten questions
    if CACHE_FILE.exists():
        cache = json.loads(CACHE_FILE.read_text())
    else:
        cache = {}

    # Step 2: Return cached result if available
    if question in cache:
        print("Using cached query")
        return cache[question]

    # Step 3: Rewrite using Gemini
    llm = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash"
    )

    prompt = ChatPromptTemplate.from_template(
        """
Rewrite the following question to improve document retrieval.

Rules:
1. Preserve the original meaning.
2. Use appropriate motor insurance terminology.
3. Preserve policy numbers, claim IDs and identifiers.
4. Do not invent information.
5. Return only the rewritten question.

Question: {question}
"""
    )

    chain = prompt | llm | StrOutputParser()

    rewritten = chain.invoke({
        "question": question
    }, config=llm_config()).strip()

    rewritten = rewritten or question

    # Step 4: Save rewritten question
    cache[question] = rewritten

    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(
        json.dumps(cache, indent=4)
    )

    return rewritten