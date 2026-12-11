"""Тесттерге ортақ дайындық: уақытша дерекқор."""
import json
import tempfile
import unittest
from pathlib import Path

from app import db

SEED = Path(__file__).resolve().parent.parent / "data" / "faq_seed.json"
_DATA = json.loads(SEED.read_text(encoding="utf-8"))
SEED_COUNT = sum(len(c["faq"]) for c in _DATA["categories"])
SEED_CATEGORIES = len(_DATA["categories"])


class DbTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.db_path = self.tmp / "test.sqlite"
        self.conn = db.connect(self.db_path)
        db.init_db(self.conn)

    def tearDown(self):
        self.conn.close()
        self._tmp.cleanup()

    def load_seed(self):
        return db.load_seed(self.conn, SEED)
