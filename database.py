import sqlite3
import csv
import os

DB_PATH = "vocab.db"

class VocabDatabase:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS words (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    word TEXT NOT NULL UNIQUE,
                    phonetic TEXT,
                    meaning TEXT NOT NULL,
                    example TEXT
                )
            """)

    def import_csv(self, file_path):
        """Read a UTF-8 CSV file and insert words into SQLite. Duplicate words are silently skipped."""
        added_count = 0
        with open(file_path, mode="r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            with sqlite3.connect(self.db_path) as conn:
                for row in reader:
                    word = row.get("word", "").strip()
                    phonetic = row.get("phonetic", "").strip()
                    meaning = row.get("meaning", "").strip()
                    example = row.get("example", "").strip()
                    
                    if word and meaning:
                        cursor = conn.execute("""
                            INSERT OR IGNORE INTO words (word, phonetic, meaning, example)
                            VALUES (?, ?, ?, ?)
                        """, (word, phonetic, meaning, example))
                        if cursor.rowcount > 0:
                            added_count += 1
        return added_count

    def get_all_words(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM words")
            return [dict(row) for row in cursor.fetchall()]