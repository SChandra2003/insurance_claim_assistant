from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, HTTPException

from knowledgehub.api import review_store
from knowledgehub.api.dependencies import log_audit_event
from knowledgehub.schemas.review import ReviewCreateRequest, ReviewDecisionRequest, ReviewItem

router = APIRouter(prefix="/reviews", tags=["Human Reviews"])


@router.get("/pending")
def list_reviews():
    return {"reviews": review_store.list_items()}


@router.post("/create", response_model=ReviewItem)
def create_review(payload: ReviewCreateRequest):
    review_id = f"REV-{uuid.uuid4().hex[:8].upper()}"
    item = {
        "review_id": review_id,
        "claim_id": payload.claim_id,
        "summary": payload.summary,
        "proposed_action": payload.proposed_action,
        "status": "pending",
        "reviewer_notes": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": None,
    }
    review_store.create_item(item)
    log_audit_event("reviews.create", f"review_id={review_id} claim_id={payload.claim_id}")
    return ReviewItem(**item)


@router.post("/decide", response_model=ReviewItem)
def decide_review(payload: ReviewDecisionRequest):
    if payload.decision == "approved" and payload.approved_amount is None:
        raise HTTPException(status_code=422, detail="Enter the approved reimbursement amount.")
    item = review_store.update_item(payload.review_id, {
        "status": payload.decision,
        "reviewer_notes": payload.reviewer_notes,
        "reviewed_by": payload.reviewed_by,
        "approved_amount": str(payload.approved_amount) if payload.decision == "approved" else None,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    })
    if item is None:
        raise HTTPException(status_code=404, detail=f"Review {payload.review_id} not found")
    log_audit_event("reviews.decide", f"review_id={payload.review_id} decision={payload.decision}")
    return ReviewItem(**item)
