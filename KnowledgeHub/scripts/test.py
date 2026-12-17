from dotenv import load_dotenv
from langchain_groq import ChatGroq

from knowledgehub.observability.tracing import llm_config


load_dotenv()

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0
)

response = llm.invoke("Hello!", config=llm_config())
print(response.content)