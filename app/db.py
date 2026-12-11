"""Дерекқормен жұмыс: қосылу, схема және бастапқы деректер."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

REQUIRED_TABLES = ("categories", "faq", "query_log", "admins")

SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    icon TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS faq (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    question    TEXT NOT NULL,
    answer      TEXT NOT NULL,
    keywords    TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS query_log (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    query_text     TEXT NOT NULL,
    matched_faq_id INTEGER REFERENCES faq(id) ON DELETE SET NULL,
    score          REAL NOT NULL DEFAULT 0,
    answered       INTEGER NOT NULL DEFAULT 0 CHECK (answered IN (0, 1)),
    created_at     TEXT NOT NULL,
    source         TEXT NOT NULL DEFAULT 'faq'
);
CREATE TABLE IF NOT EXISTS chat_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    source TEXT NOT NULL,
    rating INTEGER NOT NULL CHECK(rating IN (-1, 1)),
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_feedback_created ON chat_feedback(created_at);
CREATE TABLE IF NOT EXISTS admins (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_faq_category ON faq(category_id);
CREATE INDEX IF NOT EXISTS idx_log_created ON query_log(created_at);
"""


def connect(path: str | Path) -> sqlite3.Connection:
    """Дерекқорға қосылады (жолдар сөздік ретінде, сыртқы кілттер қосулы)."""
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def migrate(conn: sqlite3.Connection) -> None:
    """Ескі дерекқорды жаңа схемаға келтіреді (categories.icon бағанын қосады)."""
    columns = {row[1] for row in conn.execute("PRAGMA table_info(categories)")}
    if "icon" not in columns:
        conn.execute("ALTER TABLE categories ADD COLUMN icon TEXT NOT NULL DEFAULT ''")
    log_columns = {row[1] for row in conn.execute("PRAGMA table_info(query_log)")}
    if "source" not in log_columns:
        conn.execute("ALTER TABLE query_log ADD COLUMN source TEXT NOT NULL DEFAULT 'faq'")
    conn.commit()


def init_db(conn: sqlite3.Connection) -> None:
    """Кестелерді жасайды (бар болса, тимейді) және ескі схеманы жаңартады."""
    conn.executescript(SCHEMA)
    migrate(conn)


def sync_seed(conn: sqlite3.Connection, seed_path: str | Path) -> int:
    """JSON-дағы жоқ санаттар мен FAQ жазбаларын қосады (барларына тимейді).

    Қайтарады: қосылған FAQ жазбаларының саны.
    """
    data = json.loads(Path(seed_path).read_text(encoding="utf-8"))
    added = 0
    for category in data["categories"]:
        icon = category.get("icon", "")
        conn.execute(
            "INSERT OR IGNORE INTO categories (name, icon) VALUES (?, ?)",
            (category["name"], icon),
        )
        row = conn.execute(
            "SELECT id, icon FROM categories WHERE name = ?", (category["name"],)
        ).fetchone()
        if icon and not row["icon"]:
            conn.execute("UPDATE categories SET icon = ? WHERE id = ?", (icon, row["id"]))
        existing = {
            r[0]
            for r in conn.execute("SELECT question FROM faq WHERE category_id = ?", (row["id"],))
        }
        for item in category["faq"]:
            if item["question"] in existing:
                continue
            conn.execute(
                "INSERT INTO faq (category_id, question, answer, keywords) VALUES (?, ?, ?, ?)",
                (row["id"], item["question"], item["answer"], item.get("keywords", "")),
            )
            added += 1
    conn.commit()
    return added


def load_seed(conn: sqlite3.Connection, seed_path: str | Path) -> int:
    """Бастапқы FAQ жүктейді. FAQ бос болғанда ғана жұмыс істейді."""
    if conn.execute("SELECT COUNT(*) FROM faq").fetchone()[0] > 0:
        return 0
    return sync_seed(conn, seed_path)
