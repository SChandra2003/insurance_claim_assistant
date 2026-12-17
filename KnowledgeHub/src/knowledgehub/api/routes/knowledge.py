from fastapi import APIRouter, HTTPException

from knowledgehub.api.dependencies import log_audit_event
from knowledgehub.rag.chain import generate_answer
from knowledgehub.schemas.documents import (
    KnowledgeQueryRequest,
    KnowledgeQueryResponse,
)


router = APIRouter(
    prefix="/knowledge",
    tags=["Knowledge & RAG"]
)


@router.post("/ask", response_model=KnowledgeQueryResponse)
def ask_knowledge_hub(payload: KnowledgeQueryRequest):

    try:
        result = generate_answer(
            question=payload.question,
            session_id=payload.session_id,
            access_level=payload.access_level,
            source_type=payload.source_type,
        )

        log_audit_event(
            "knowledge.ask",
            f"access_level={payload.access_level}"
        )

        return KnowledgeQueryResponse(session_id=payload.session_id, **result)

    except HTTPException:
        raise

    except Exception as exc:

        log_audit_event(
            "knowledge.ask",
            str(exc),
            status="error"
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to generate knowledge answer"
        ) from exc