from fastapi import APIRouter
from knowledgehub.api.dependencies import get_audit_logs

router = APIRouter(prefix="/audit", tags=["Audit"])


@router.get("/logs")
def list_audit_logs():
    return {"logs": get_audit_logs()}
