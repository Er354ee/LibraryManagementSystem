"""
app.py
------
Front end for the Library Management System, written with Tkinter
(Python's built-in GUI library, so nothing extra has to be installed).

There is one tab for each table: Books, Members and Loans.
Each tab has the same layout:

    left  : a form to type a record + Add / Update / Delete / Clear buttons
    top   : a search bar (choose a field, type text, press Search)
    right : a table showing the records; click a row to load it into the form

Run:   python app.py
"""

import sqlite3
import time
import tkinter as tk
from tkinter import ttk, messagebox

import database as db

COL_WIDTHS = {"isbn": 120, "title": 215, "author": 120, "genre": 115,
              "publisher": 150, "year": 50, "copies": 55, "name": 150,
              "email": 230, "phone": 110, "member_type": 95, "join_date": 95,
              "issue_date": 95, "due_date": 95, "return_date": 95}
NUMBER_FIELDS = {"year", "copies", "book_id", "member_id"}
REQUIRED = {
    "books": ["isbn", "title", "author"],
    "members": ["name"],
    "loans": ["book_id", "member_id", "issue_date", "due_date"],
}


class TableTab(ttk.Frame):
    """One tab that gives full Insert / Read / Update / Delete / Search
    for one table. The same class is reused for all three tables."""

    def __init__(self, parent, conn, table, status):
        super().__init__(parent, padding=10)
        self.conn, self.table, self.status = conn, table, status
        self.info = db.TABLES[table]
        self.entries = {}
        self._build_form()
        self._build_search()
        self._build_table()
        self.show_all()

    # ------------------------------------------------------------ layout
    def _build_form(self):
        form = ttk.LabelFrame(self, text=f" {self.info['title'][:-1]} details ", padding=10)
        form.grid(row=0, column=0, rowspan=2, sticky="ns", padx=(0, 10))
        for r, (col, label) in enumerate(zip(self.info["columns"], self.info["labels"])):
            ttk.Label(form, text=label).grid(row=r, column=0, sticky="w", pady=3)
            e = ttk.Entry(form, width=30)
            e.grid(row=r, column=1, pady=3)
            if col == self.info["key"]:
                e.state(["readonly"])          # IDs are created automatically
            self.entries[col] = e
        if self.table == "loans":
            ttk.Label(form, text="Dates: YYYY-MM-DD", foreground="grey").grid(
                row=len(self.entries), column=1, sticky="w")

        btns = ttk.Frame(form)
        btns.grid(row=len(self.entries) + 1, column=0, columnspan=2, pady=(12, 0))
        for i, (txt, cmd) in enumerate([("Add", self.add), ("Update", self.update),
                                        ("Delete", self.delete), ("Clear", self.clear)]):
            ttk.Button(btns, text=txt, command=cmd, width=9).grid(row=0, column=i, padx=2)

    def _build_search(self):
        bar = ttk.Frame(self)
        bar.grid(row=0, column=1, sticky="ew", pady=(0, 8))
        ttk.Label(bar, text="Search by").pack(side="left")
        labels = dict(zip(self.info["columns"], self.info["labels"]))
        self.search_options = {labels[c]: c for c in self.info["searchable"]}
        self.search_field = ttk.Combobox(bar, values=list(self.search_options),
                                         state="readonly", width=12)
        self.search_field.current(1 if len(self.search_options) > 1 else 0)
        self.search_field.pack(side="left", padx=5)
        self.search_text = ttk.Entry(bar, width=24)
        self.search_text.pack(side="left", padx=5)
        self.search_text.bind("<Return>", lambda e: self.search())
        ttk.Button(bar, text="Search", command=self.search).pack(side="left", padx=2)
        ttk.Button(bar, text="Show All", command=self.show_all).pack(side="left", padx=2)
        ttk.Button(bar, text="Delete Results", command=self.delete_results).pack(side="left", padx=2)

    def _build_table(self):
        box = ttk.Frame(self)
        box.grid(row=1, column=1, sticky="nsew")
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)
        self.tree = ttk.Treeview(box, columns=self.info["columns"], show="headings", height=20)
        for col, label in zip(self.info["columns"], self.info["labels"]):
            self.tree.heading(col, text=label)
            self.tree.column(col, width=COL_WIDTHS.get(col, 80), minwidth=50, anchor="w")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    # ------------------------------------------------------------ helpers
    def fill_table(self, rows, message):
        self.tree.delete(*self.tree.get_children())
        for row in rows:
            self.tree.insert("", "end", values=["" if v is None else v for v in row])
        self.status.set(message)

    def form_values(self):
        values = {}
        for col, e in self.entries.items():
            if col == self.info["key"]:
                continue
            text = e.get().strip()
            if not text:
                if col in REQUIRED[self.table]:
                    raise ValueError(f"'{self.info['labels'][self.info['columns'].index(col)]}' is required.")
                values[col] = None
            elif col in NUMBER_FIELDS:
                if not text.isdigit():
                    raise ValueError(f"'{col}' must be a whole number.")
                values[col] = int(text)
            else:
                values[col] = text
        return values

    def selected_key(self):
        key = self.entries[self.info["key"]].get().strip()
        if not key:
            messagebox.showwarning("No record", "Click a record in the table first.")
            return None
        return int(key)

    def set_entry(self, col, value):
        e = self.entries[col]
        e.state(["!readonly"])
        e.delete(0, "end")
        e.insert(0, "" if value is None else value)
        if col == self.info["key"]:
            e.state(["readonly"])

    # ------------------------------------------------------------ actions
    def show_all(self):
        start = time.perf_counter()
        rows = db.get_all(self.conn, self.table)
        ms = (time.perf_counter() - start) * 1000
        self.fill_table(rows, f"{self.info['title']}: showing all {len(rows):,} records ({ms:.2f} ms)")

    def search(self):
        text = self.search_text.get().strip()
        if not text:
            return self.show_all()
        column = self.search_options[self.search_field.get()]
        start = time.perf_counter()
        try:
            rows = db.search(self.conn, self.table, column, text)
        except ValueError as err:
            return messagebox.showerror("Search", str(err))
        ms = (time.perf_counter() - start) * 1000
        self.fill_table(rows, f"{len(rows):,} result(s) for {self.search_field.get()} = '{text}' ({ms:.2f} ms)")

    def on_select(self, _event=None):
        sel = self.tree.selection()
        if sel:
            for col, val in zip(self.info["columns"], self.tree.item(sel[0], "values")):
                self.set_entry(col, val)

    def clear(self):
        for col in self.entries:
            self.set_entry(col, "")
        self.tree.selection_remove(self.tree.selection())

    def add(self):
        try:
            new_id = db.insert(self.conn, self.table, self.form_values())
        except (ValueError, sqlite3.Error) as err:
            return messagebox.showerror("Could not add", self.explain(err))
        self.clear()
        self.show_all()
        self.status.set(f"Record added with ID {new_id}.")

    def update(self):
        key = self.selected_key()
        if key is None:
            return
        try:
            db.update(self.conn, self.table, key, self.form_values())
        except (ValueError, sqlite3.Error) as err:
            return messagebox.showerror("Could not update", self.explain(err))
        self.show_all()
        self.status.set(f"Record {key} updated.")

    def delete(self):
        key = self.selected_key()
        if key is None:
            return
        if messagebox.askyesno("Delete", f"Delete record {key}? This cannot be undone."):
            db.delete(self.conn, self.table, key)
            self.clear()
            self.show_all()
            self.status.set(f"Record {key} deleted.")

    def delete_results(self):
        """Delete every record found by the current search."""
        text = self.search_text.get().strip()
        if not text:
            return messagebox.showinfo("Delete", "Search first, then delete the results.")
        column = self.search_options[self.search_field.get()]
        rows = db.search(self.conn, self.table, column, text)
        if not rows:
            return messagebox.showinfo("Delete", "No matching records.")
        if messagebox.askyesno("Delete", f"Delete all {len(rows)} matching record(s)?"):
            for row in rows:
                db.delete(self.conn, self.table, row[0])
            self.show_all()
            self.status.set(f"{len(rows)} record(s) deleted.")

    @staticmethod
    def explain(err):
        msg = str(err)
        if "UNIQUE" in msg:
            return "That value already exists (ISBN and email must be unique)."
        if "FOREIGN KEY" in msg:
            return "The Book ID or Member ID does not exist."
        if "CHECK" in msg:
            return "A value is out of range (check year, copies or member type)."
        return msg


class LibraryApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Library Management System")
        self.geometry("1400x680")
        self.minsize(1000, 520)
        ttk.Style(self).theme_use("clam")

        self.conn = db.connect()
        db.create_tables(self.conn)

        header = ttk.Label(self, text="Library Management System",
                           font=("Segoe UI", 16, "bold"), padding=(10, 8))
        header.pack(anchor="w")

        self.status = tk.StringVar(value="Ready")
        tabs = ttk.Notebook(self)
        tabs.pack(fill="both", expand=True, padx=10)
        for table in db.TABLES:
            tabs.add(TableTab(tabs, self.conn, table, self.status), text=db.TABLES[table]["title"])
        # refresh the list and status bar whenever another tab is opened
        tabs.bind("<<NotebookTabChanged>>",
                  lambda e: self.nametowidget(tabs.select()).show_all())
        ttk.Label(self, textvariable=self.status, relief="sunken", anchor="w",
                  padding=(8, 3)).pack(fill="x", side="bottom")
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def on_close(self):
        self.conn.close()
        self.destroy()


if __name__ == "__main__":
    LibraryApp().mainloop()
