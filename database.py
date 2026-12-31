import sqlite3
import bcrypt

from pathlib import Path


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

DB_PATH = Path(__file__).resolve().parent / "expenses.db"


def get_connection():

    conn = sqlite3.connect(
        DB_PATH,
        timeout=10
    )

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON")

    return conn


# ==========================================
# CREATE DATABASE TABLES
# ==========================================

def create_database():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                username TEXT NOT NULL UNIQUE,

                password_hash TEXT NOT NULL,

                created_at TEXT DEFAULT CURRENT_TIMESTAMP

            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                user_id INTEGER NOT NULL,

                date TEXT NOT NULL,

                category TEXT NOT NULL,

                amount_paise INTEGER NOT NULL
                    CHECK (amount_paise > 0),

                description TEXT,

                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE

            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS budgets (

                user_id INTEGER NOT NULL,

                year INTEGER NOT NULL,

                month INTEGER NOT NULL
                    CHECK (month BETWEEN 1 AND 12),

                amount_paise INTEGER NOT NULL
                    CHECK (amount_paise >= 0),

                PRIMARY KEY (user_id, year, month),

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE

            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_expenses_user_date
            ON expenses(user_id, date)
        """)


# ==========================================
# USER REGISTRATION
# ==========================================

def register_user(username, password):

    username = username.strip().lower()

    if not username or len(password) < 12:
        return False

    password_hash = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    try:

        with get_connection() as conn:

            conn.execute(
                """
                INSERT INTO users
                (username, password_hash)

                VALUES (?, ?)
                """,
                (
                    username,
                    password_hash
                )
            )

        return True

    except sqlite3.IntegrityError:

        return False


# ==========================================
# USER LOGIN
# ==========================================

def login_user(username, password):

    username = username.strip().lower()

    with get_connection() as conn:

        user = conn.execute(
            """
            SELECT id, username, password_hash

            FROM users

            WHERE username = ?
            """,
            (username,)
        ).fetchone()

    if user is None:
        return None

    valid_password = bcrypt.checkpw(
        password.encode("utf-8"),
        user["password_hash"].encode("utf-8")
    )

    if valid_password:

        return {
            "id": user["id"],
            "username": user["username"]
        }

    return None


# ==========================================
# ADD EXPENSE
# ==========================================

def add_expense(
    user_id,
    expense_date,
    category,
    amount_paise,
    description
):

    with get_connection() as conn:

        conn.execute(
            """
            INSERT INTO expenses

            (
                user_id,
                date,
                category,
                amount_paise,
                description
            )

            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                str(expense_date),
                category,
                amount_paise,
                description
            )
        )


# ==========================================
# GET USER EXPENSES
# ==========================================

def get_expenses(user_id):

    with get_connection() as conn:

        rows = conn.execute(
            """
            SELECT

                id,
                date,
                category,
                amount_paise,
                description

            FROM expenses

            WHERE user_id = ?

            ORDER BY date DESC, id DESC
            """,
            (user_id,)
        ).fetchall()

    return [dict(row) for row in rows]


# ==========================================
# DELETE EXPENSE
# ==========================================

def delete_expense(user_id, expense_id):

    with get_connection() as conn:

        cursor = conn.execute(
            """
            DELETE FROM expenses

            WHERE id = ?
            AND user_id = ?
            """,
            (
                expense_id,
                user_id
            )
        )

        return cursor.rowcount > 0


# ==========================================
# SAVE MONTHLY BUDGET
# ==========================================

def save_monthly_budget(
    user_id,
    year,
    month,
    amount_paise
):

    with get_connection() as conn:

        conn.execute(
            """
            INSERT INTO budgets

            (
                user_id,
                year,
                month,
                amount_paise
            )

            VALUES (?, ?, ?, ?)

            ON CONFLICT(user_id, year, month)

            DO UPDATE SET

                amount_paise = excluded.amount_paise
            """,
            (
                user_id,
                year,
                month,
                amount_paise
            )
        )


# ==========================================
# GET MONTHLY BUDGET
# ==========================================

def get_monthly_budget(user_id, year, month):

    with get_connection() as conn:

        row = conn.execute(
            """
            SELECT amount_paise

            FROM budgets

            WHERE user_id = ?

            AND year = ?

            AND month = ?
            """,
            (
                user_id,
                year,
                month
            )
        ).fetchone()

    if row:
        return row["amount_paise"]

    return 0