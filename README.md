# Library Management System

Semester project for **Introduction to ICT Lab (Fall 2026)**, BS Artificial Intelligence, Bahria University Islamabad.

The project is a desktop database application for a small library. It stores **books, members and loans** in an SQLite database with **4,100 records**, including 2,000 books. Users can **Insert, Read, Update, Delete and Search** records through a Python Tkinter interface.

## Features

- Three tables (Books, Members, Loans) linked by primary and foreign keys
- Add, update and delete records through a form
- Search by ID, ISBN, title, author, genre, name, email and more
  - ID fields use an exact match
  - Text fields use a partial match, so "harry" finds "Harry Potter"
- Delete every record returned by a search with the "Delete Results" button
- Input checks: required fields, whole numbers, unique ISBN and email, valid year, and existing Book ID and Member ID for loans
- `speed_test.py` measures which search query is fastest and explains why, using SQLite's query plan

## How to run

You need Python 3.10 or newer. Tkinter and SQLite are included with Python on Windows and macOS, so nothing has to be installed.

```
python seed_data.py     # creates library.db with 4,100 sample records
python app.py           # opens the application
python speed_test.py    # runs the search speed comparison
```

## Files

| File | Purpose |
|---|---|
| `database.py` | Creates the tables and contains the insert, read, update, delete and search functions |
| `seed_data.py` | Generates the 2,000 books, 600 members and 1,500 loans |
| `app.py` | Tkinter user interface |
| `speed_test.py` | Search performance experiment |
| `docs/` | ERD, class diagram, screenshots and speed results |

## Group members

- Khalid Abdirahman Jama (01-134252-150)
- - Abdimalik Said Hussein (01-134252-153)

All records are fictional and were generated for testing.
