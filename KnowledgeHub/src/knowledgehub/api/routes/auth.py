import hashlib
from pathlib import Path
import sqlite3
from typing import Literal, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from knowledgehub.tools.claims import get_claim_details

DB_PATH = Path("storage/users.db")
router = APIRouter(prefix="/auth", tags=["Auth"])


def _get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            claim_id TEXT
        )
        """
    )
    cols = [r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
    if "claim_id" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN claim_id TEXT")
    conn.execute(
        "INSERT OR IGNORE INTO users (username, password_hash, role, claim_id) VALUES (?, ?, ?, ?)",
        ("admin", _hash_password("admin123"), "admin", None),
    )
    conn.commit()
    return conn


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


class AuthRequest(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)
    role: Literal["user", "admin"] = "user"
    claim_id: Optional[str] = None


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


@router.post("/signup")
def signup(payload: AuthRequest):
    claim_id = payload.claim_id.strip() if payload.claim_id else None
    if payload.role == "user":
        if not claim_id:
            raise HTTPException(status_code=400, detail="Invalid claim_id")
        claim_res = get_claim_details.invoke({"claim_id": claim_id})
        if isinstance(claim_res, dict) and "error" in claim_res:
            raise HTTPException(status_code=400, detail="Invalid claim_id")

    conn = _get_conn()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, role, claim_id) VALUES (?, ?, ?, ?)",
            (payload.username.strip(), _hash_password(payload.password), payload.role, claim_id),
        )
        conn.commit()
        return {"username": payload.username.strip(), "role": payload.role, "claim_id": claim_id}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Username already exists")
    finally:
        conn.close()


@router.post("/login")
def login(payload: LoginRequest):
    conn = _get_conn()
    try:
        row = conn.execute(
            "SELECT username, password_hash, role, claim_id FROM users WHERE username = ?",
            (payload.username.strip(),),
        ).fetchone()
        if not row or row[1] != _hash_password(payload.password):
            raise HTTPException(status_code=401, detail="Invalid username or password")
        return {"username": row[0], "role": row[2], "claim_id": row[3]}
    finally:
        conn.close()
