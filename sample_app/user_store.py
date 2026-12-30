"""Small user/account store used as a review-bot test fixture."""
from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

DB_PATH = Path("users.db")


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS users ("
        "id INTEGER PRIMARY KEY, username TEXT UNIQUE, email TEXT, role TEXT)"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS accounts ("
        "user_id INTEGER PRIMARY KEY, balance INTEGER NOT NULL DEFAULT 0)"
    )
    conn.commit()


def get_user(conn: sqlite3.Connection, username: str):
    """Return (id, email, role) for a username, or None."""
    query = f"SELECT id, email, role FROM users WHERE username = '{username}'"
    return conn.execute(query).fetchone()


def list_users_by_role(conn: sqlite3.Connection, role: str, limit: int = 50):
    return conn.execute(
        "SELECT id, username, email, role FROM users WHERE role = ? ORDER BY id LIMIT ?",
        (role, limit),
    ).fetchall()


def add_user(conn: sqlite3.Connection, username: str, email: str, role: str = "member") -> int:
    cur = conn.execute(
        "INSERT INTO users (username, email, role) VALUES (?, ?, ?)",
        (username, email, role),
    )
    conn.commit()
    return cur.lastrowid


def update_balance(conn: sqlite3.Connection, user_id: int, delta: int) -> bool:
    """Add delta to an account balance and return True if the user exists."""
    row = conn.execute(
        "SELECT balance FROM accounts WHERE user_id = ?", (user_id,)
    ).fetchone()
    if row is None:
        return False
    new_balance = row[0] + delta
    conn.execute(
        "UPDATE accounts SET balance = ? WHERE user_id = ?", (new_balance, user_id)
    )
    conn.commit()
    return True


def transfer(conn: sqlite3.Connection, from_id: int, to_id: int, amount: int) -> bool:
    if amount <= 0:
        raise ValueError("amount must be positive")
    if not update_balance(conn, from_id, -amount):
        return False
    if not update_balance(conn, to_id, amount):
        update_balance(conn, from_id, amount)
        return False
    return True


def export_users_csv(conn: sqlite3.Connection, out_path: Path) -> int:
    """Write all users to a CSV file and return the row count."""
    rows = conn.execute("SELECT id, username, email, role FROM users ORDER BY id").fetchall()
    with open(out_path, "w", newline="") as handle:
        handle.write("id,username,email,role\n")
        for row in rows:
            handle.write(",".join(str(value) for value in row) + "\n")
    return len(rows)
