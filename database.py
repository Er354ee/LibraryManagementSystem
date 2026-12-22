"""
database.py
-----------
All database work for the Library Management System.

The database is SQLite: a single file (library.db) that Python can use
without installing any server. This module creates the tables and provides
the basic operations used by the user interface:

    insert, read (get all), update, delete and search.
"""

import sqlite3
from pathlib import Path

DB_FILE = Path(__file__).with_name("library.db")

# Each table is described once here. The user interface reads this
# description, so the same screen code works for Books, Members and Loans.
TABLES = {
    "books": {
        "title": "Books",
        "key": "book_id",
        "columns": ["book_id", "isbn", "title", "author", "genre",
                    "publisher", "year", "copies"],
        "labels": ["Book ID", "ISBN", "Title", "Author", "Genre",
                   "Publisher", "Year", "Copies"],
        "searchable": ["book_id", "isbn", "title", "author", "genre"],
    },
    "members": {
        "title": "Members",
        "key": "member_id",
        "columns": ["member_id", "name", "email", "phone", "member_type",
                    "join_date"],
        "labels": ["Member ID", "Name", "Email", "Phone", "Member Type",
                   "Join Date"],
        "searchable": ["member_id", "name", "email", "member_type"],
    },
    "loans": {
        "title": "Loans",
        "key": "loan_id",
        "columns": ["loan_id", "book_id", "member_id", "issue_date",
                    "due_date", "return_date"],
        "labels": ["Loan ID", "Book ID", "Member ID", "Issue Date",
                   "Due Date", "Return Date"],
        "searchable": ["loan_id", "book_id", "member_id", "issue_date"],
    },
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    book_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    isbn        TEXT    NOT NULL UNIQUE,
    title       TEXT    NOT NULL,
    author      TEXT    NOT NULL,
    genre       TEXT,
    publisher   TEXT,
    year        INTEGER CHECK (year BETWEEN 1450 AND 2100),
    copies      INTEGER NOT NULL DEFAULT 1 CHECK (copies >= 0)
);

CREATE TABLE IF NOT EXISTS members (
    member_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    email       TEXT UNIQUE,
    phone       TEXT,
    member_type TEXT CHECK (member_type IN ('Student', 'Faculty', 'Staff')),
    join_date   TEXT
);

CREATE TABLE IF NOT EXISTS loans (
    loan_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id     INTEGER NOT NULL REFERENCES books(book_id) ON DELETE CASCADE,
    member_id   INTEGER NOT NULL REFERENCES members(member_id) ON DELETE CASCADE,
    issue_date  TEXT NOT NULL,
    due_date    TEXT NOT NULL,
    return_date TEXT
);

-- Indexes make searching these columns fast (see speed_test.py).
CREATE INDEX IF NOT EXISTS idx_books_author  ON books(author);
CREATE INDEX IF NOT EXISTS idx_members_name  ON members(name);
CREATE INDEX IF NOT EXISTS idx_loans_book    ON loans(book_id);
CREATE INDEX IF NOT EXISTS idx_loans_member  ON loans(member_id);
"""


def connect(db_file=DB_FILE):
    """Open the database and switch on foreign-key checking."""
    conn = sqlite3.connect(db_file)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables(conn):
    """Create all tables and indexes if they do not exist yet."""
    conn.executescript(SCHEMA)
    conn.commit()


# ---------------------------------------------------------------- CRUD

def insert(conn, table, values):
    """INSERT a new record. `values` is a dict of column -> value.
    The primary key is created automatically, so it is skipped."""
    info = TABLES[table]
    cols = [c for c in info["columns"] if c != info["key"] and c in values]
    sql = (f"INSERT INTO {table} ({', '.join(cols)}) "
           f"VALUES ({', '.join('?' for _ in cols)})")
    cur = conn.execute(sql, [values[c] for c in cols])
    conn.commit()
    return cur.lastrowid


def get_all(conn, table, limit=None):
    """READ all records (newest first)."""
    info = TABLES[table]
    sql = f"SELECT {', '.join(info['columns'])} FROM {table} ORDER BY {info['key']} DESC"
    if limit:
        sql += f" LIMIT {int(limit)}"
    return conn.execute(sql).fetchall()


def update(conn, table, key_value, values):
    """UPDATE the record whose primary key equals key_value."""
    info = TABLES[table]
    cols = [c for c in info["columns"] if c != info["key"] and c in values]
    sql = (f"UPDATE {table} SET {', '.join(c + ' = ?' for c in cols)} "
           f"WHERE {info['key']} = ?")
    cur = conn.execute(sql, [values[c] for c in cols] + [key_value])
    conn.commit()
    return cur.rowcount


def delete(conn, table, key_value):
    """DELETE the record whose primary key equals key_value."""
    info = TABLES[table]
    cur = conn.execute(f"DELETE FROM {table} WHERE {info['key']} = ?", (key_value,))
    conn.commit()
    return cur.rowcount


def search(conn, table, column, text):
    """SEARCH records.
    ID and number columns use an exact match (=); text columns use a
    partial match (LIKE '%text%'), so 'harry' finds 'Harry Potter'."""
    info = TABLES[table]
    if column not in info["searchable"]:
        raise ValueError(f"Cannot search by {column}")
    cols = ", ".join(info["columns"])
    if column.endswith("_id"):
        sql = f"SELECT {cols} FROM {table} WHERE {column} = ?"
        params = (text.strip(),)
    else:
        sql = f"SELECT {cols} FROM {table} WHERE {column} LIKE ? ORDER BY {column}"
        params = (f"%{text.strip()}%",)
    return conn.execute(sql, params).fetchall()


def count(conn, table):
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
