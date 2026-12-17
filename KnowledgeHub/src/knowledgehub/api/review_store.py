"""Durable reimbursement requests and their latest decisions."""
from contextlib import closing, contextmanager
import json
from pathlib import Path
import sqlite3

DB_PATH = Path("storage/reviews.sqlite3")


@contextmanager
def _database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB_PATH)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS reviews (id TEXT PRIMARY KEY, item TEXT NOT NULL)")
        yield db


def list_items():
    with _database() as db:
        return [json.loads(row[0]) for row in db.execute("SELECT item FROM reviews ORDER BY rowid")]


def create_item(item):
    with _database() as db:
        db.execute("INSERT OR IGNORE INTO reviews VALUES (?, ?)", (item["review_id"], json.dumps(item)))
        row = db.execute("SELECT item FROM reviews WHERE id = ?", (item["review_id"],)).fetchone()
        return json.loads(row[0])


def update_item(review_id, changes):
    with _database() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT item FROM reviews WHERE id = ?", (review_id,)).fetchone()
        if row is None:
            return None
        item = json.loads(row[0])
        item.update(changes)
        db.execute("UPDATE reviews SET item = ? WHERE id = ?", (json.dumps(item), review_id))
        return item
