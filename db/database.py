import os
import sqlite3
from contextlib import contextmanager
from typing import Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "agenx.db")


def init_db() -> None:
    """
    Initializes the SQLite database and creates the reviews table if it doesn't exist.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pr_title TEXT NOT NULL,
                repo_name TEXT NOT NULL,
                author TEXT NOT NULL,
                review_content TEXT NOT NULL,
                severity TEXT DEFAULT 'info',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


@contextmanager
def get_db_connection():
    """
    Context manager to obtain a SQLite connection and ensure it closes cleanly.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def save_review(
    pr_title: str,
    repo_name: str,
    author: str,
    review_content: str,
    severity: str = "info",
) -> Dict:
    """
    Saves a new review to the database and returns the persisted record.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO reviews (pr_title, repo_name, author, review_content, severity)
            VALUES (?, ?, ?, ?, ?)
            """,
            (pr_title, repo_name, author, review_content, severity),
        )
        new_id = cursor.lastrowid
        conn.commit()
        cursor.execute("SELECT * FROM reviews WHERE id = ?", (new_id,))
        row = cursor.fetchone()
        return dict(row) if row else {}


def get_all_reviews() -> List[Dict]:
    """
    Fetches all reviews from the database, newest first.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM reviews ORDER BY created_at DESC, id DESC")
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def delete_review(review_id: int) -> bool:
    """
    Deletes a review by ID. Returns True if a row was deleted.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM reviews WHERE id = ?", (review_id,))
        conn.commit()
        return cursor.rowcount > 0
