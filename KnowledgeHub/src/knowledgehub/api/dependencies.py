from datetime import datetime, timezone
from typing import Any, Dict, List

_AUDIT_LOGS: List[Dict[str, Any]] = []


def log_audit_event(action: str, detail: str, status: str = "success") -> None:
    _AUDIT_LOGS.append({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "detail": detail,
        "status": status,
    })
    if len(_AUDIT_LOGS) > 200:
        del _AUDIT_LOGS[0]


def get_audit_logs() -> List[Dict[str, Any]]:
    return list(reversed(_AUDIT_LOGS))
