"""
seed_data.py
------------
Fills the database with realistic sample (fictional) records:

    2,000 books + 600 members + 1,500 loans = 4,100 records

Run it once:   python seed_data.py
It deletes any old library.db first, so you always start from the same data.
A fixed random seed means everyone who runs it gets identical records.
"""

import random
from datetime import date, timedelta

import database as db

random.seed(2026)

ADJECTIVES = ["Silent", "Hidden", "Lost", "Golden", "Broken", "Endless", "Secret",
              "Distant", "Burning", "Frozen", "Forgotten", "Final", "Ancient",
              "Bright", "Dark", "Quiet", "Crimson", "Wild", "Hollow", "Last"]
NOUNS = ["River", "Kingdom", "Garden", "City", "Mountain", "Ocean", "Empire",
         "Journey", "Promise", "Shadow", "Storm", "Valley", "Mirror", "Desert",
         "Letter", "Island", "Forest", "Bridge", "Star", "Code"]
TECH = ["Python Programming", "Data Structures", "Machine Learning",
        "Database Systems", "Computer Networks", "Artificial Intelligence",
        "Discrete Mathematics", "Operating Systems", "Web Development",
        "Deep Learning", "Linear Algebra", "Statistics", "Cyber Security",
        "Cloud Computing", "Software Engineering"]
TECH_FORMS = ["Introduction to {}", "{} Made Simple", "Practical {}",
              "{}: A Beginner's Guide", "Advanced {}", "Fundamentals of {}"]
FIRST = ["Ahmed", "Ali", "Ayesha", "Fatima", "Hamza", "Hassan", "Zainab", "Bilal",
         "Sara", "Usman", "Maryam", "Omar", "Hira", "Imran", "Amna", "Khalid",
         "Noor", "Saad", "Iqra", "Faisal", "Sana", "Tariq", "Mehwish", "Asad",
         "John", "Emma", "David", "Sophia", "Michael", "Olivia", "James", "Grace"]
LAST = ["Khan", "Ahmed", "Malik", "Hussain", "Raza", "Iqbal", "Siddiqui", "Qureshi",
        "Shah", "Butt", "Chaudhry", "Sheikh", "Mirza", "Abbasi", "Javed", "Aslam",
        "Smith", "Brown", "Taylor", "Wilson", "Clark", "Walker", "Hall", "Young"]
GENRES = ["Fiction", "Computer Science", "Mathematics", "History", "Science",
          "Biography", "Business", "Poetry", "Religion", "Self-Help"]
PUBLISHERS = ["Pearson", "Oxford University Press", "McGraw-Hill", "Penguin",
              "O'Reilly Media", "Cambridge University Press", "Wiley",
              "HarperCollins", "Sang-e-Meel", "Springer"]


def make_isbn(n):
    """Build a valid ISBN-13 (978 prefix + 9 digits + check digit)."""
    digits = f"978{n:09d}"
    total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(digits))
    return digits + str((10 - total % 10) % 10)


def make_book(i):
    genre = random.choice(GENRES)
    if genre in ("Computer Science", "Mathematics"):
        title = random.choice(TECH_FORMS).format(random.choice(TECH))
    else:
        title = f"The {random.choice(ADJECTIVES)} {random.choice(NOUNS)}"
    if random.random() < 0.3:
        title += f", Volume {random.randint(1, 5)}"
    return {
        "isbn": make_isbn(100000 + i * 7),
        "title": title,
        "author": f"{random.choice(FIRST)} {random.choice(LAST)}",
        "genre": genre,
        "publisher": random.choice(PUBLISHERS),
        "year": random.randint(1960, 2026),
        "copies": random.randint(1, 8),
    }


def make_member(i):
    first, last = random.choice(FIRST), random.choice(LAST)
    joined = date(2020, 1, 1) + timedelta(days=random.randint(0, 2400))
    return {
        "name": f"{first} {last}",
        "email": f"{first.lower()}.{last.lower()}{i}@example.com",
        "phone": f"03{random.randint(0, 4)}{random.randint(0, 9)}-{random.randint(1000000, 9999999)}",
        "member_type": random.choices(["Student", "Faculty", "Staff"], [80, 12, 8])[0],
        "join_date": joined.isoformat(),
    }


def make_loan(n_books, n_members):
    issued = date(2025, 1, 1) + timedelta(days=random.randint(0, 700))
    due = issued + timedelta(days=14)
    returned = None
    if issued < date(2026, 11, 20) and random.random() < 0.8:
        returned = (issued + timedelta(days=random.randint(1, 20))).isoformat()
    return {
        "book_id": random.randint(1, n_books),
        "member_id": random.randint(1, n_members),
        "issue_date": issued.isoformat(),
        "due_date": due.isoformat(),
        "return_date": returned,
    }


def main(n_books=2000, n_members=600, n_loans=1500):
    if db.DB_FILE.exists():
        db.DB_FILE.unlink()
    conn = db.connect()
    db.create_tables(conn)

    def bulk(table, rows):
        cols = list(rows[0].keys())
        conn.executemany(
            f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})",
            [[r[c] for c in cols] for r in rows])

    bulk("books", [make_book(i) for i in range(n_books)])
    bulk("members", [make_member(i) for i in range(n_members)])
    bulk("loans", [make_loan(n_books, n_members) for _ in range(n_loans)])
    conn.commit()

    total = 0
    for t in db.TABLES:
        c = db.count(conn, t)
        total += c
        print(f"{db.TABLES[t]['title']:<8} {c:>6,} records")
    print(f"{'Total':<8} {total:>6,} records  ->  {db.DB_FILE.name}")
    conn.close()


if __name__ == "__main__":
    main()
