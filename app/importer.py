"""CSV арқылы FAQ импорттау: валидация, транзакция және есеп."""
from __future__ import annotations

import csv
import io
import sqlite3
from dataclasses import dataclass

from app import service

REQUIRED_COLUMNS = {"category", "question", "answer"}
OPTIONAL_COLUMNS = {"keywords"}
MAX_ROWS = 1000


@dataclass(frozen=True)
class ImportReport:
    """Импорт нәтижесі."""

    imported: int
    skipped: int


def import_faq_csv(conn: sqlite3.Connection, content: bytes | str) -> ImportReport:
    """FAQ CSV файлын тексеріп, толықтай бір транзакцияда импорттайды.

    Бағандар: category, question, answer, keywords. Бір қате болса, ешбір
    жол сақталмайды және ValidationError қайтарылады.
    """
    if isinstance(content, bytes):
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise service.ValidationError("CSV файлы UTF-8 кодтауында болуы керек.") from exc
    elif isinstance(content, str):
        text = content
    else:
        raise service.ValidationError("CSV файлының мазмұны дұрыс емес.")

    if not text.strip():
        raise service.ValidationError("CSV файлы бос болмауы керек.")
    try:
        reader = csv.DictReader(io.StringIO(text, newline=""))
        columns = {name.strip().lower() for name in (reader.fieldnames or []) if name}
        missing = REQUIRED_COLUMNS - columns
        unknown = columns - REQUIRED_COLUMNS - OPTIONAL_COLUMNS
        if missing:
            raise service.ValidationError(
                "CSV бағандары жетіспейді: " + ", ".join(sorted(missing))
            )
        if unknown:
            raise service.ValidationError(
                "CSV ішінде белгісіз бағандар бар: " + ", ".join(sorted(unknown))
            )

        rows = list(reader)
    except csv.Error as exc:
        raise service.ValidationError(f"CSV құрылымы қате: {exc}") from exc

    if len(rows) > MAX_ROWS:
        raise service.ValidationError(f"Бір импортта {MAX_ROWS} жолдан артық жіберуге болмайды.")
    if not rows:
        raise service.ValidationError("CSV файлында деректер жолы жоқ.")

    imported = 0
    try:
        for number, raw in enumerate(rows, start=2):
            row = {str(k).strip().lower(): (v or "") for k, v in raw.items() if k}
            category_name = row.get("category", "").strip()
            if not category_name:
                raise service.ValidationError(f"{number}-жол: category бос.")
            category = conn.execute(
                "SELECT id FROM categories WHERE name = ?", (category_name,)
            ).fetchone()
            if category is None:
                raise service.ValidationError(
                    f"{number}-жол: «{category_name}» санаты табылмады. Алдымен санат қосыңыз."
                )
            service.create_faq(
                conn,
                category["id"],
                row.get("question", ""),
                row.get("answer", ""),
                row.get("keywords", ""),
                commit=False,
            )
            imported += 1
        conn.commit()
    except service.ServiceError:
        conn.rollback()
        raise
    except sqlite3.Error as exc:
        conn.rollback()
        raise service.ValidationError(f"{number}-жол: деректер базасына жазу қатесі.") from exc

    return ImportReport(imported=imported, skipped=0)
