"""Бірінші іске қосуда дерекқорды өзі дайындау: үлгі FAQ және әдепкі әкімші."""
from __future__ import annotations

from app import db, service

DEFAULT_ADMIN = ("admin", "admin12345")


def first_run_setup(app, first_run: bool) -> bool:
    """Жаңа дерекқорға FAQ жүктеп, әкімші қосады. Қайтарады: баптау жасалды ма."""
    if not first_run:
        return False
    conn = db.connect(app.config["DATABASE"])
    try:
        db.load_seed(conn, app.config["SEED_FILE"])
        if service.admin_count(conn) == 0:
            service.create_admin(conn, *DEFAULT_ADMIN)
    finally:
        conn.close()
    return True
