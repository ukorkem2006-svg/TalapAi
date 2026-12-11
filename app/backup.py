"""Дерекқордың сақтық көшірмесі және қалпына келтіру (SQLite backup API)."""
from __future__ import annotations

import re
import tempfile
import shutil
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from app import db
from app.db import REQUIRED_TABLES

_NAME_RE = re.compile(r"(backup|pre_restore)_\d{8}_\d{6}(_\d+)?\.sqlite")
_REQUIRED_COLUMNS = {
    "categories": {"id", "name"},
    "faq": {"id", "category_id", "question", "answer", "keywords"},
    "query_log": {"id", "query_text", "matched_faq_id", "score", "answered", "created_at"},
    "admins": {"id", "username", "password_hash"},
    "chat_feedback": {"id", "question", "source", "rating", "created_at"},
}


class BackupError(Exception):
    """Сақтық көшірме немесе қалпына келтіру қатесі."""


def create_backup(db_path, backup_dir, prefix: str = "backup", now: datetime | None = None) -> Path:
    """Дерекқордың көшірмесін backup_dir ішіне уақыт белгісімен жасайды."""
    db_path = Path(db_path)
    if not db_path.exists():
        raise BackupError("Дерекқор файлы табылмады.")
    backup_dir = Path(backup_dir)
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = (now or datetime.now()).strftime("%Y%m%d_%H%M%S")
    target = backup_dir / f"{prefix}_{stamp}.sqlite"
    counter = 1
    while target.exists():
        target = backup_dir / f"{prefix}_{stamp}_{counter}.sqlite"
        counter += 1
    with closing(sqlite3.connect(str(db_path))) as src, closing(sqlite3.connect(str(target))) as dst:
        src.backup(dst)
    return target


def list_backups(backup_dir) -> list[dict]:
    """Көшірмелер тізімі (жаңасы бірінші)."""
    backup_dir = Path(backup_dir)
    if not backup_dir.is_dir():
        return []
    items = []
    for path in backup_dir.iterdir():
        if path.is_file() and _NAME_RE.fullmatch(path.name):
            stat = path.stat()
            items.append(
                {
                    "name": path.name,
                    "size": stat.st_size,
                    "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds"),
                }
            )
    items.sort(key=lambda i: (i["modified"], i["name"]), reverse=True)
    return items


def resolve_backup(backup_dir, name: str) -> Path:
    """Файл атын тексеріп, толық жолын береді (жол өзгертуден қорғау)."""
    if not isinstance(name, str) or not _NAME_RE.fullmatch(name):
        raise BackupError("Көшірме атауы дұрыс емес.")
    path = Path(backup_dir) / name
    if not path.is_file():
        raise BackupError("Көшірме табылмады.")
    return path


def validate_backup_file(path) -> None:
    """Файл дұрыс SQLite дерекқоры екенін және қажетті кестелері барын тексереді."""
    path = Path(path)
    try:
        with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)) as conn:
            status = conn.execute("PRAGMA integrity_check").fetchone()[0]
            if status != "ok":
                raise BackupError("Көшірме бүлінген (integrity_check сәтсіз).")
            tables = {
                row[0]
                for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
            }
            missing = [t for t in REQUIRED_TABLES if t not in tables]
            if missing:
                raise BackupError("Көшірмеде кестелер жоқ: " + ", ".join(missing))
            for table, required in _REQUIRED_COLUMNS.items():
                if table in tables:
                    columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
                    if not required.issubset(columns):
                        raise BackupError(f"Көшірмедегі «{table}» кестесінің құрылымы сәйкес емес.")
    except sqlite3.DatabaseError:
        raise BackupError("Файл дұрыс SQLite дерекқоры емес.") from None


def restore_backup(db_path, backup_dir, name: str, *, require_admin: bool = False) -> dict:
    """Көшірмені тексеріп, дерекқорды қалпына келтіреді.

    Алдымен ағымдағы күйдің қауіпсіздік көшірмесі (pre_restore_...) жасалады.
    """
    source = resolve_backup(backup_dir, name)
    validate_backup_file(source)
    try:
        with closing(sqlite3.connect(":memory:")) as candidate:
            with closing(sqlite3.connect(f"{source.resolve().as_uri()}?mode=ro", uri=True)) as src:
                src.backup(candidate)

            # Validate legacy migrations before changing the active database.
            db.init_db(candidate)
            if candidate.execute("PRAGMA foreign_key_check").fetchone() is not None:
                raise BackupError("Көшірмеде өзара байланысы бұзылған жазбалар бар.")
            if require_admin and candidate.execute("SELECT 1 FROM admins LIMIT 1").fetchone() is None:
                raise BackupError("Көшірмеде панельге кіре алатын әкімші аккаунты жоқ.")

            safety = create_backup(db_path, backup_dir, prefix="pre_restore")
            with closing(sqlite3.connect(str(db_path))) as dst:
                candidate.backup(dst)
    except sqlite3.DatabaseError as exc:
        raise BackupError("Көшірмені қалпына келтіру мүмкін болмады.") from exc
    return {"restored": name, "safety_copy": safety.name}


def import_backup(backup_dir, contents: bytes, now: datetime | None = None) -> Path:
    """Validate a downloaded SQLite file and store as an importable backup.

    Never trust the uploaded filename or let it influence the destination path.
    """
    if not isinstance(contents, bytes) or not contents or len(contents) > 950_000:
        raise BackupError("SQLite файлы бос немесе 950 КБ-тан үлкен.")
    folder = Path(backup_dir)
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(prefix="check_", suffix=".sqlite", dir=folder, delete=False) as fh:
        temp = Path(fh.name)
        fh.write(contents)
    try:
        validate_backup_file(temp)
        stamp = (now or datetime.now()).strftime("%Y%m%d_%H%M%S")
        target = folder / f"backup_{stamp}.sqlite"
        idx = 1
        while target.exists():
            target = folder / f"backup_{stamp}_{idx}.sqlite"
            idx += 1
        shutil.move(str(temp), str(target))
        return target
    finally:
        temp.unlink(missing_ok=True)
