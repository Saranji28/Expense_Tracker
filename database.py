import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "expenses.db"


def get_connection():
    return sqlite3.connect(DB_PATH, timeout=10)


def create_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                category TEXT NOT NULL,
                amount_paise INTEGER NOT NULL
                    CHECK (amount_paise > 0),
                description TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)


def add_expense(expense_date, category, amount_paise, description):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO expenses
                (date, category, amount_paise, description)
            VALUES (?, ?, ?, ?)
            """,
            (
                str(expense_date),
                category,
                amount_paise,
                description
            )
        )


def get_expenses():
    with get_connection() as conn:
        cursor = conn.execute("""
            SELECT id, date, category, amount_paise, description
            FROM expenses
            ORDER BY date DESC, id DESC
        """)

        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]


def delete_expense(expense_id):
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM expenses WHERE id = ?",
            (expense_id,)
        )
        return cursor.rowcount > 0


def save_monthly_budget(amount_paise):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO settings (key, value)
            VALUES ('monthly_budget', ?)
            ON CONFLICT(key)
            DO UPDATE SET value = excluded.value
        """, (str(amount_paise),))


def get_monthly_budget():
    with get_connection() as conn:
        row = conn.execute("""
            SELECT value FROM settings
            WHERE key = 'monthly_budget'
        """).fetchone()

    return int(row[0]) if row else 0