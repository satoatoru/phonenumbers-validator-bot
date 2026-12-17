"""History and language per user, in SQLite. Stores keys, not translated text."""

from __future__ import annotations

import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    number TEXT NOT NULL,
    valid INTEGER NOT NULL,
    active INTEGER NOT NULL,
    carrier TEXT NOT NULL DEFAULT '',
    region TEXT NOT NULL DEFAULT '',
    country_name TEXT NOT NULL DEFAULT '',
    type_key TEXT NOT NULL DEFAULT 'unknown',
    created TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_history_user ON history (user_id, id DESC);
CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, lang TEXT NOT NULL);
"""


@dataclass(frozen=True)
class Record:
    number: str
    valid: bool
    active: bool
    carrier: str
    region: str
    country_name: str
    type_key: str
    created: str


class Storage:
    def __init__(self, path: Path | str, now: Callable[[], datetime] = datetime.now) -> None:
        self._now = now
        self._lock = threading.Lock()  # one connection shared by worker threads
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        with self._lock:
            self._db.executescript(SCHEMA)

    def get_lang(self, user_id: int) -> Optional[str]:
        with self._lock:
            row = self._db.execute("SELECT lang FROM users WHERE user_id=?", (user_id,)).fetchone()
        return row["lang"] if row else None

    def set_lang(self, user_id: int, lang: str) -> None:
        with self._lock, self._db:
            self._db.execute("INSERT INTO users (user_id, lang) VALUES (?, ?) "
                             "ON CONFLICT(user_id) DO UPDATE SET lang=excluded.lang", (user_id, lang))

    def add(self, user_id: int, record: Record) -> None:
        with self._lock, self._db:
            self._db.execute(
                "INSERT INTO history (user_id, number, valid, active, carrier, region, country_name, type_key, created) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (user_id, record.number, int(record.valid), int(record.active), record.carrier, record.region,
                 record.country_name, record.type_key, self._now().strftime("%Y-%m-%d %H:%M")))

    def recent(self, user_id: int, limit: int) -> list[Record]:
        with self._lock:
            rows = self._db.execute(
                "SELECT * FROM history WHERE user_id=? ORDER BY id DESC LIMIT ?", (user_id, limit)).fetchall()
        return [Record(r["number"], bool(r["valid"]), bool(r["active"]), r["carrier"], r["region"],
                       r["country_name"], r["type_key"], r["created"]) for r in rows]

    def forget(self, user_id: int) -> int:
        """Delete everything stored about this user. Returns the number of deleted history rows."""
        with self._lock, self._db:
            count = self._db.execute("DELETE FROM history WHERE user_id=?", (user_id,)).rowcount
            self._db.execute("DELETE FROM users WHERE user_id=?", (user_id,))
        return count

    def close(self) -> None:
        with self._lock:
            self._db.close()
