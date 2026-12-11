import unittest

from app import importer, service
from tests.base import DbTestCase


class CsvImportTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.category_id = service.create_category(self.conn, "Қабылдау")

    def test_imports_valid_utf8_csv(self):
        content = "category,question,answer,keywords\nҚабылдау,Құжаттар?,Құжаттар тізімі,құжат"
        report = importer.import_faq_csv(self.conn, content.encode("utf-8"))
        self.assertEqual(report.imported, 1)
        self.assertEqual(service.list_faq(self.conn)[0]["question"], "Құжаттар?")

    def test_rejects_missing_column_and_keeps_database_unchanged(self):
        content = "category,question\nҚабылдау,Сұрақ"
        with self.assertRaises(service.ValidationError):
            importer.import_faq_csv(self.conn, content)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM faq").fetchone()[0], 0)

    def test_rejects_unknown_category_and_rolls_back_previous_rows(self):
        content = (
            "category,question,answer\n"
            "Қабылдау,Бірінші?,Жауап\n"
            "Жоқ санат,Екінші?,Жауап"
        )
        with self.assertRaises(service.ValidationError):
            importer.import_faq_csv(self.conn, content)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM faq").fetchone()[0], 0)

    def test_rejects_invalid_encoding(self):
        with self.assertRaises(service.ValidationError):
            importer.import_faq_csv(self.conn, b"\xff\xfe")

    def test_accepts_utf8_bom(self):
        content = "category,question,answer\nҚабылдау,Сұрақ?,Жауап"
        report = importer.import_faq_csv(self.conn, b"\xef\xbb\xbf" + content.encode("utf-8"))
        self.assertEqual(report.imported, 1)


if __name__ == "__main__":
    unittest.main()
