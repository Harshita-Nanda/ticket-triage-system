"""
database.py
Simple SQLite helpers: create the table, save tickets, read tickets, count stats.
"""
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tickets.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # lets us read rows like dictionaries
    return conn


def init_db():
    """Create the tickets table if it does not exist yet."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_text TEXT NOT NULL,
                category TEXT,
                priority TEXT,
                sentiment TEXT,
                assigned_team TEXT,
                suggested_reply TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def save_ticket(ticket_text, result):
    """Save a ticket and its AI classification. Returns the new row as a dict."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO tickets (ticket_text, category, priority, sentiment,
                                 assigned_team, suggested_reply)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                ticket_text,
                result.category,
                result.priority,
                result.sentiment,
                result.assigned_team,
                result.suggested_reply,
            ),
        )
        row = conn.execute("SELECT * FROM tickets WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return dict(row)


def get_tickets(category=None, priority=None):
    """Return all tickets, newest first, optionally filtered."""
    query = "SELECT * FROM tickets WHERE 1=1"
    params = []
    if category:
        query += " AND category = ?"
        params.append(category)
    if priority:
        query += " AND priority = ?"
        params.append(priority)
    query += " ORDER BY id DESC"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def count_by(column):
    """Count tickets grouped by one column, e.g. {'P1': 3, 'P2': 5}."""
    if column not in ("category", "priority", "sentiment"):
        raise ValueError("Invalid column")
    with get_connection() as conn:
        rows = conn.execute(
            f"SELECT {column} AS label, COUNT(*) AS total FROM tickets "
            f"GROUP BY {column} ORDER BY {column}"
        ).fetchall()
    return {row["label"]: row["total"] for row in rows}


def get_stats():
    """Everything the dashboard needs in one dictionary."""
    with get_connection() as conn:
        total = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
    return {
        "total": total,
        "category": count_by("category"),
        "priority": count_by("priority"),
        "sentiment": count_by("sentiment"),
    }
