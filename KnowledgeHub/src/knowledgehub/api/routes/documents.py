from pathlib import Path
from typing import List
from fastapi import APIRouter

from knowledgehub.api.dependencies import log_audit_event
from knowledgehub.schemas.documents import DocumentInfo

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.get("/list", response_model=List[DocumentInfo])
def list_raw_documents():
    raw_dir = Path("data/raw")
    docs: List[DocumentInfo] = []
    if not raw_dir.exists():
        return docs

    for category_dir in sorted(raw_dir.iterdir()):
        if not category_dir.is_dir():
            continue
        for file_path in sorted(category_dir.iterdir()):
            if file_path.is_file():
                docs.append(
                    DocumentInfo(
                        category=category_dir.name,
                        filename=file_path.name,
                        path=str(file_path).replace("\\", "/"),
                        size_bytes=file_path.stat().st_size,
                    )
                )
    log_audit_event("documents.list", f"count={len(docs)}")
    return docs
