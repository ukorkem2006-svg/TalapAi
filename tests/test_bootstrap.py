import tempfile
import unittest
from pathlib import Path

from app import create_app, db, service
from app.bootstrap import DEFAULT_ADMIN, first_run_setup
from tests.base import SEED_COUNT


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        tmp = Path(self._tmp.name)
        self.app = create_app({"TESTING": True, "DATABASE": str(tmp / "b.sqlite"),
                               "BACKUP_DIR": str(tmp / "bk")})

    def tearDown(self):
        self._tmp.cleanup()

    def _conn(self):
        return db.connect(self.app.config["DATABASE"])

    def test_first_run_seeds_and_creates_admin(self):
        self.assertTrue(first_run_setup(self.app, True))
        conn = self._conn()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM faq").fetchone()[0], SEED_COUNT)
        self.assertIsNotNone(service.authenticate(conn, *DEFAULT_ADMIN))
        conn.close()

    def test_not_first_run_does_nothing(self):
        self.assertFalse(first_run_setup(self.app, False))
        conn = self._conn()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM faq").fetchone()[0], 0)
        conn.close()

    def test_repeated_setup_does_not_duplicate(self):
        first_run_setup(self.app, True)
        first_run_setup(self.app, True)
        conn = self._conn()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM faq").fetchone()[0], SEED_COUNT)
        self.assertEqual(service.admin_count(conn), 1)
        conn.close()
