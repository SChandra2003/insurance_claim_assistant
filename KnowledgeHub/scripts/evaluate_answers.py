import json
import time

from pydantic import BaseModel, Field
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

from knowledgehub.observability.tracing import llm_config
from knowledgehub.rag.chain import generate_answer


load_dotenv()


class EvaluationResult(BaseModel):
    faithfulness: float = Field(ge=0, le=1)
    relevance: float = Field(ge=0, le=1)


def main():

    with open("data/evaluation/rag_golden_questions.json") as file:
        questions = json.load(file)

    llm = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite"
    )

    parser = PydanticOutputParser(
        pydantic_object=EvaluationResult
    )

    prompt = ChatPromptTemplate.from_template(
        """
You are evaluating a RAG system.

Evaluate the generated answer using two metrics:

Faithfulness:
How well is the answer supported by the retrieved context?
Score 1.0 if all factual claims are supported.
Score 0.0 if factual claims are unsupported.
Use intermediate scores for partially supported answers.

Relevance:
How directly does the answer address the user's question?
Score 1.0 for a complete and relevant answer.
Score 0.0 for an irrelevant answer.
Use intermediate scores for partially relevant answers.

For insufficient evidence, a clear refusal to invent information
is faithful. Judge relevance based on whether the response
appropriately addresses the question.

Question:
{question}

Retrieved Context:
{context}

Generated Answer:
{answer}

Return only the requested structured output.

{format_instructions}
"""
    )

    chain = prompt | llm | parser

    total_faithfulness = 0
    total_relevance = 0
    total_time = 0

    for item in questions:

        start = time.perf_counter()

        result = generate_answer(item["question"])

        context = "\n\n".join(
            source["content"]
            for source in result["sources"]
        )

        evaluation = chain.invoke({
            "question": item["question"],
            "context": context,
            "answer": result["answer"],
            "format_instructions": parser.get_format_instructions()
        }, config=llm_config())

        elapsed = time.perf_counter() - start

        total_faithfulness += evaluation.faithfulness
        total_relevance += evaluation.relevance
        total_time += elapsed

        print(
            f"{item['id']}: "
            f"Faithfulness={evaluation.faithfulness:.2f}, "
            f"Relevance={evaluation.relevance:.2f}, "
            f"Time={elapsed:.2f}s"
        )

    count = len(questions)

    print("\nFINAL RESULTS")
    print(f"Average Faithfulness: {total_faithfulness / count:.3f}")
    print(f"Average Relevance: {total_relevance / count:.3f}")
    print(f"Average Time: {total_time / count:.2f}s")

    print("\nCONFIGURATION")
    print("Generator: Existing RAG chain")
    print("Evaluator: gemini-3.5-flash-lite")
    print("Retrieval: Chroma, top 4")
    print(f"Questions: {count}")


if __name__ == "__main__":
    main()