from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from knowledgehub.api.routes import audit, auth, claims, documents, knowledge, reviews

app = FastAPI(
    title="KnowledgeHub API",
    description="FastAPI routing for KnowledgeHub RAG, Claims Workflows, Multi-Agent Assessment, and Human Reviews.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(knowledge.router)
app.include_router(claims.router)
app.include_router(documents.router)
app.include_router(reviews.router)
app.include_router(audit.router)

print("[LLM] Callback logging enabled in this FastAPI terminal.", flush=True)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "knowledgehub-api"}
