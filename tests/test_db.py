import sqlite3

from app import db
from tests.base import SEED, SEED_CATEGORIES, SEED_COUNT, DbTestCase


class DbTests(DbTestCase):
    def test_schema_has_required_tables(self):
        names = {r[0] for r in self.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for table in db.REQUIRED_TABLES:
            self.assertIn(table, names)

    def test_init_db_is_idempotent(self):
        db.init_db(self.conn)
        db.init_db(self.conn)

    def test_foreign_key_enforced(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO faq (category_id, question, answer) VALUES (999, 'q', 'a')"
            )

    def test_seed_loads_all_entries(self):
        self.assertEqual(self.load_seed(), SEED_COUNT)
        count = self.conn.execute("SELECT COUNT(*) FROM faq").fetchone()[0]
        self.assertEqual(count, SEED_COUNT)

    def test_seed_is_not_loaded_twice(self):
        self.load_seed()
        self.assertEqual(self.load_seed(), 0)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM faq").fetchone()[0], SEED_COUNT)

    def test_seed_has_many_categories_with_icons(self):
        self.load_seed()
        rows = self.conn.execute("SELECT name, icon FROM categories").fetchall()
        self.assertEqual(len(rows), SEED_CATEGORIES)
        self.assertGreaterEqual(len(rows), 10)
        self.assertTrue(all(r["icon"] for r in rows))

    def test_sync_seed_adds_only_missing(self):
        self.load_seed()
        cat = self.conn.execute("SELECT id FROM categories LIMIT 1").fetchone()["id"]
        self.conn.execute("DELETE FROM faq WHERE id = (SELECT MIN(id) FROM faq WHERE category_id = ?)", (cat,))
        self.conn.commit()
        self.assertEqual(db.sync_seed(self.conn, SEED), 1)
        self.assertEqual(db.sync_seed(self.conn, SEED), 0)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM faq").fetchone()[0], SEED_COUNT)

    def test_migrate_adds_icon_to_old_database(self):
        old = sqlite3.connect(str(self.tmp / "old.sqlite"))
        old.row_factory = sqlite3.Row
        old.executescript("""
            CREATE TABLE categories (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE);
            INSERT INTO categories (name) VALUES ('Ескі санат');
        """)
        db.init_db(old)
        row = old.execute("SELECT name, icon FROM categories").fetchone()
        self.assertEqual((row["name"], row["icon"]), ("Ескі санат", ""))
        db.init_db(old)  # қайталап шақыру қауіпсіз
        old.close()
