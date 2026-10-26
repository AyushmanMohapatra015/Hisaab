import sqlite3
from pathlib import Path

from .errors import SpeechError


class CallBudget:
    """Persistent hard cap on HTTP attempts, not a claim about provider credits."""

    def __init__(self, path: Path, limit: int):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path, self.limit = path, limit
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS usage (id INTEGER PRIMARY KEY, calls INTEGER NOT NULL)")
            db.execute("INSERT OR IGNORE INTO usage VALUES (1, 0)")

    def reserve(self):
        with sqlite3.connect(self.path, timeout=15) as db:
            db.execute("BEGIN IMMEDIATE")
            used = db.execute("SELECT calls FROM usage WHERE id=1").fetchone()[0]
            if used >= self.limit:
                raise SpeechError("call_budget_exhausted")
            db.execute("UPDATE usage SET calls=calls+1 WHERE id=1")

    @property
    def remaining(self):
        with sqlite3.connect(self.path) as db:
            used = db.execute("SELECT calls FROM usage WHERE id=1").fetchone()[0]
        return max(0, self.limit - used)
