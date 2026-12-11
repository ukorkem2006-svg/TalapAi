import sqlite3
from datetime import datetime

from app import backup, service
from tests.base import SEED_COUNT, DbTestCase


class BackupTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.load_seed()
        self.backup_dir = self.tmp / "backups"

    def _count(self):
        return self.conn.execute("SELECT COUNT(*) FROM faq").fetchone()[0]

    def test_create_and_list(self):
        path = backup.create_backup(self.db_path, self.backup_dir)
        self.assertTrue(path.exists())
        names = [b["name"] for b in backup.list_backups(self.backup_dir)]
        self.assertEqual(names, [path.name])

    def test_same_second_names_do_not_collide(self):
        now = datetime(2026, 1, 1, 12, 0, 0)
        a = backup.create_backup(self.db_path, self.backup_dir, now=now)
        b = backup.create_backup(self.db_path, self.backup_dir, now=now)
        self.assertNotEqual(a.name, b.name)

    def test_restore_returns_deleted_data(self):
        path = backup.create_backup(self.db_path, self.backup_dir)
        self.conn.execute("DELETE FROM faq")
        self.conn.commit()
        self.assertEqual(self._count(), 0)
        info = backup.restore_backup(self.db_path, self.backup_dir, path.name)
        self.assertEqual(info["restored"], path.name)
        self.assertEqual(self._count(), SEED_COUNT)
        self.assertTrue((self.backup_dir / info["safety_copy"]).exists())

    def test_restore_rejects_path_traversal(self):
        for bad in ("../test.sqlite", "..\\x.sqlite", "backup_1.sqlite", "/etc/passwd", ""):
            with self.assertRaises(backup.BackupError):
                backup.restore_backup(self.db_path, self.backup_dir, bad)

    def test_restore_rejects_missing_file(self):
        self.backup_dir.mkdir()
        with self.assertRaises(backup.BackupError):
            backup.restore_backup(self.db_path, self.backup_dir, "backup_20260101_000000.sqlite")

    def test_restore_rejects_non_sqlite_file(self):
        self.backup_dir.mkdir()
        fake = self.backup_dir / "backup_20260101_000000.sqlite"
        fake.write_text("бұл дерекқор емес", encoding="utf-8")
        with self.assertRaises(backup.BackupError):
            backup.restore_backup(self.db_path, self.backup_dir, fake.name)
        self.assertEqual(self._count(), SEED_COUNT)  # ағымдағы дерекқор бұзылмады

    def test_restore_rejects_db_without_required_tables(self):
        self.backup_dir.mkdir()
        other = self.backup_dir / "backup_20260101_000000.sqlite"
        conn = sqlite3.connect(str(other))
        conn.execute("CREATE TABLE foo (x INTEGER)")
        conn.commit()
        conn.close()
        with self.assertRaises(backup.BackupError):
            backup.restore_backup(self.db_path, self.backup_dir, other.name)
        self.assertEqual(self._count(), SEED_COUNT)

    def test_backup_missing_db(self):
        with self.assertRaises(backup.BackupError):
            backup.create_backup(self.tmp / "nope.sqlite", self.backup_dir)

    def test_restore_rejects_missing_required_column_without_touching_live_database(self):
        candidate = backup.create_backup(self.db_path, self.backup_dir)
        with sqlite3.connect(candidate) as conn:
            conn.execute("ALTER TABLE faq DROP COLUMN question")
        conn.close()

        with self.assertRaises(backup.BackupError):
            backup.restore_backup(self.db_path, self.backup_dir, candidate.name)

        self.assertTrue(service.ask(self.conn, "грант")["answered"])
        self.assertEqual([item["name"] for item in backup.list_backups(self.backup_dir)], [candidate.name])

    def test_restore_stages_migration_before_replacing_live_database(self):
        candidate = backup.create_backup(self.db_path, self.backup_dir)
        with sqlite3.connect(candidate) as conn:
            conn.executescript("DROP TABLE chat_feedback; CREATE VIEW chat_feedback AS SELECT 1 AS id;")
        conn.close()

        with self.assertRaises(backup.BackupError):
            backup.restore_backup(self.db_path, self.backup_dir, candidate.name)

        self.assertEqual(service.feedback_stats(self.conn)["total"], 0)

    def test_list_backups_ignores_foreign_files(self):
        self.backup_dir.mkdir()
        (self.backup_dir / "notes.txt").write_text("x", encoding="utf-8")
        self.assertEqual(backup.list_backups(self.backup_dir), [])
        self.assertEqual(backup.list_backups(self.tmp / "missing"), [])

    def test_service_still_works_after_restore(self):
        path = backup.create_backup(self.db_path, self.backup_dir)
        backup.restore_backup(self.db_path, self.backup_dir, path.name)
        self.assertTrue(service.ask(self.conn, "грант")["answered"])

    def test_restore_old_schema_backup_is_migrated(self):
        self.backup_dir.mkdir()
        old = self.backup_dir / "backup_20250101_000000.sqlite"
        conn = sqlite3.connect(str(old))
        conn.executescript("""
            CREATE TABLE categories (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE);
            CREATE TABLE faq (id INTEGER PRIMARY KEY AUTOINCREMENT, category_id INTEGER NOT NULL,
                question TEXT NOT NULL, answer TEXT NOT NULL, keywords TEXT NOT NULL DEFAULT '');
            CREATE TABLE query_log (id INTEGER PRIMARY KEY AUTOINCREMENT, query_text TEXT NOT NULL,
                matched_faq_id INTEGER, score REAL NOT NULL DEFAULT 0, answered INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL);
            CREATE TABLE admins (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password_hash TEXT);
            INSERT INTO categories (name) VALUES ('Ескі');
        """)
        conn.commit()
        conn.close()
        backup.restore_backup(self.db_path, self.backup_dir, old.name)
        self.assertEqual(service.list_categories(self.conn)[0]["name"], "Ескі")
