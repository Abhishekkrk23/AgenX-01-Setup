import sqlite3
import json
import os
from contextlib import contextmanager

DB_PATH = "agenx.db"

def init_db():
    """
    Initializes the SQLite database and creates the reviews table if it doesn't exist.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pr_title TEXT NOT NULL,
                repo_name TEXT NOT NULL,
                author TEXT NOT NULL,
                review_content TEXT NOT NULL,
                severity TEXT DEFAULT 'info',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()

@contextmanager
def get_db_connection():
    """
    Context manager to easily get a database connection and ensure it closes.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row # Allows us to access columns by name
    try:
        yield conn
    finally:
        conn.close()

def save_review(pr_title: str, repo_name: str, author: str, review_content: str, severity: str = "info"):
    """
    Saves a new review to the database.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO reviews (pr_title, repo_name, author, review_content, severity)
            VALUES (?, ?, ?, ?, ?)
        ''', (pr_title, repo_name, author, review_content, severity))
        conn.commit()

def get_all_reviews():
    """
    Fetches all reviews from the database.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM reviews ORDER BY created_at DESC')
        rows = cursor.fetchall()
        
        # Convert rows to dictionaries
        return [dict(row) for row in rows]
