"""Persistent chat turns, scoped by endpoint and conversation."""
import json
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

DB_PATH = Path("storage/conversations.sqlite3")
RECENT_TURNS = 20


@contextmanager
def _database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB_PATH)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS turns (
            id INTEGER PRIMARY KEY, conversation TEXT NOT NULL,
            question TEXT NOT NULL, answer TEXT NOT NULL
        )""")
        db.execute("CREATE INDEX IF NOT EXISTS chat_turns ON turns(conversation, id)")
        db.execute("CREATE TABLE IF NOT EXISTS recorded_turns (thread_id TEXT PRIMARY KEY)")
        yield db


class Conversation:
    def __init__(self, session_id, scope, access_level=None, source_type=None):
        self.key = json.dumps([scope, session_id, access_level, source_type])

    def history(self):
        # Retain the introduction even when older turns leave the prompt.
        with _database() as db:
            rows = db.execute("""
                SELECT question, answer FROM turns WHERE id IN (
                    SELECT id FROM turns WHERE conversation = ? ORDER BY id DESC LIMIT ?
                ) OR id = (SELECT MIN(id) FROM turns WHERE conversation = ?)
                ORDER BY id
            """, (self.key, RECENT_TURNS, self.key)).fetchall()
        return [dict(question=q, answer=a) for q, a in rows]

    def append(self, question, answer, *, thread_id=None):
        with _database() as db:
            if thread_id:
                inserted = db.execute("INSERT OR IGNORE INTO recorded_turns VALUES (?)", (thread_id,))
                if not inserted.rowcount:
                    return
            db.execute("INSERT INTO turns(conversation, question, answer) VALUES (?, ?, ?)",
                       (self.key, question, answer))
