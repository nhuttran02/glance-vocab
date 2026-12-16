import sqlite3
import csv

DB_PATH = "vocab.db"


class VocabDatabase:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS words (
                    id       INTEGER PRIMARY KEY AUTOINCREMENT,
                    word     TEXT    NOT NULL UNIQUE,
                    phonetic TEXT,
                    meaning  TEXT    NOT NULL,
                    example  TEXT,
                    mastered INTEGER DEFAULT 0
                )
            """)
            # Safe migration: add mastered column to pre-v0.2 databases
            existing = {row[1] for row in conn.execute("PRAGMA table_info(words)")}
            if "mastered" not in existing:
                conn.execute("ALTER TABLE words ADD COLUMN mastered INTEGER DEFAULT 0")

    def import_csv(self, file_path: str) -> int:
        """Read a UTF-8 CSV file and insert words into SQLite. Duplicate words are silently skipped."""
        added = 0
        with open(file_path, mode="r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            with sqlite3.connect(self.db_path) as conn:
                for row in reader:
                    word     = row.get("word",     "").strip()
                    phonetic = row.get("phonetic",  "").strip()
                    meaning  = row.get("meaning",  "").strip()
                    example  = row.get("example",  "").strip()
                    if word and meaning:
                        cur = conn.execute(
                            "INSERT OR IGNORE INTO words (word, phonetic, meaning, example) VALUES (?, ?, ?, ?)",
                            (word, phonetic, meaning, example),
                        )
                        if cur.rowcount > 0:
                            added += 1
        return added

    def get_words(self, include_mastered: bool = False) -> list[dict]:
        """Return words from the database. Excludes mastered words unless include_mastered=True."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            sql = "SELECT * FROM words ORDER BY id" if include_mastered \
                else "SELECT * FROM words WHERE mastered = 0 ORDER BY id"
            return [dict(r) for r in conn.execute(sql).fetchall()]

    def get_all_words(self) -> list[dict]:
        """Backward-compatible alias — returns every word regardless of mastered status."""
        return self.get_words(include_mastered=True)

    def set_mastered(self, word_id: int, mastered: bool = True) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE words SET mastered = ? WHERE id = ?", (int(mastered), word_id))

    def reset_all_mastered(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE words SET mastered = 0")

    def get_random_distractors(self, exclude_word_id: int, limit: int = 3) -> list[str]:
        """Return up to `limit` random meanings from words other than exclude_word_id."""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT meaning FROM words WHERE id != ? ORDER BY RANDOM() LIMIT ?",
                (exclude_word_id, limit),
            ).fetchall()
            return [r[0] for r in rows]
