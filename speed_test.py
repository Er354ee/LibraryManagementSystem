"""
speed_test.py
-------------
Answers project questions C and D: which search query is fastest?

Each query searches the 2,000-record Books table in a different way.
Every query is run 2,000 times and the average time is reported, so the
result is stable. SQLite's EXPLAIN QUERY PLAN shows HOW each query finds
its rows: by the primary key, by an index, or by scanning the whole table.

Run:   python speed_test.py
"""

import csv
import statistics
import time

import database as db

RUNS = 2000


def main():
    conn = db.connect()
    sample = conn.execute(
        "SELECT book_id, isbn, title, author FROM books WHERE book_id = 1000").fetchone()
    book_id, isbn, title, author = sample
    word = title.split()[1] if len(title.split()) > 1 else title

    queries = [
        ("1. By Book ID (primary key)", "SELECT * FROM books WHERE book_id = ?", (book_id,)),
        ("2. By ISBN (unique index)", "SELECT * FROM books WHERE isbn = ?", (isbn,)),
        ("3. By Author (index, exact)", "SELECT * FROM books WHERE author = ?", (author,)),
        ("4. By Title (no index, exact)", "SELECT * FROM books WHERE title = ?", (title,)),
        ("5. By Title (LIKE '%word%')", "SELECT * FROM books WHERE title LIKE ?", (f"%{word}%",)),
    ]

    results = []
    print(f"Books in table: {db.count(conn, 'books'):,}   Runs per query: {RUNS:,}\n")
    print(f"{'Query':<32}{'Avg time (µs)':>14}{'Rows':>7}   How SQLite finds the rows")
    print("-" * 100)
    for name, sql, params in queries:
        times = []
        for _ in range(RUNS):
            t0 = time.perf_counter()
            rows = conn.execute(sql, params).fetchall()
            times.append((time.perf_counter() - t0) * 1_000_000)
        plan = " | ".join(r[-1] for r in conn.execute("EXPLAIN QUERY PLAN " + sql, params))
        avg = statistics.mean(times)
        results.append((name, sql, avg, len(rows), plan))
        print(f"{name:<32}{avg:>14.1f}{len(rows):>7}   {plan}")

    fastest = min(results, key=lambda r: r[2])
    slowest = max(results, key=lambda r: r[2])
    print(f"\nFastest: {fastest[0]}  ({fastest[2]:.1f} µs)")
    print(f"Slowest: {slowest[0]}  ({slowest[2]:.1f} µs), "
          f"{slowest[2] / fastest[2]:.0f}x slower than the fastest")

    # ---------- Part D: retrieving MANY records (200 books) ----------
    # The same 200 books are fetched in four different ways.
    print("\nPart D: retrieving 200 records")
    print(f"{'Query':<40}{'Avg time (µs)':>14}{'Rows':>7}   How SQLite finds the rows")
    print("-" * 100)
    conn.execute("DROP INDEX IF EXISTS idx_books_genre_tmp")
    genre = conn.execute("SELECT genre FROM books GROUP BY genre ORDER BY COUNT(*) DESC").fetchone()[0]
    many = [
        ("D1. Book ID range (primary key)", "SELECT * FROM books WHERE book_id BETWEEN ? AND ?", (1001, 1200)),
        ("D2. Genre, no index (full scan)", "SELECT * FROM books WHERE genre = ?", (genre,)),
        ("D3. Genre, with index", "SELECT * FROM books WHERE genre = ?", (genre,)),
        ("D4. All books, then filter in Python", "SELECT * FROM books", ()),
    ]
    part_d = []
    for name, sql, params in many:
        if name.startswith("D3"):
            conn.execute("CREATE INDEX idx_books_genre_tmp ON books(genre)")
        times = []
        for _ in range(RUNS // 4):
            t0 = time.perf_counter()
            rows = conn.execute(sql, params).fetchall()
            if name.startswith("D4"):
                rows = [r for r in rows if r[4] == genre]
            times.append((time.perf_counter() - t0) * 1_000_000)
        plan = " | ".join(r[-1] for r in conn.execute("EXPLAIN QUERY PLAN " + sql, params))
        avg = statistics.mean(times)
        part_d.append((name, sql, avg, len(rows), plan))
        print(f"{name:<40}{avg:>14.1f}{len(rows):>7}   {plan}")
    conn.execute("DROP INDEX IF EXISTS idx_books_genre_tmp")
    best = min(part_d, key=lambda r: r[2])
    print(f"\nFastest retrieval of many records: {best[0]}  ({best[2]:.1f} µs)")

    with open("speed_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["query", "sql", "avg_microseconds", "rows", "query_plan"])
        for r in results + part_d:
            w.writerow([r[0], r[1], f"{r[2]:.1f}", r[3], r[4]])
    print("Saved to speed_results.csv")
    conn.close()


if __name__ == "__main__":
    main()
