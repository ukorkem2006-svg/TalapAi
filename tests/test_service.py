from app import service
from tests.base import SEED_COUNT, DbTestCase


class SearchTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.load_seed()

    def test_tokenize_and_stem(self):
        self.assertEqual(service.tokenize("Құжат, ТАПСЫРУ!"), ["құжат", "тапсыру"])
        self.assertEqual(service.stem("құжаттар"), "құжат")
        self.assertEqual(service.stem("ұбт"), "ұбт")

    def test_stopwords_removed(self):
        self.assertEqual(service.significant_stems("қалай и как"), [])

    def test_finds_relevant_answer_kazakh(self):
        res = service.search(self.conn, "Қандай құжаттар қажет?")
        self.assertTrue(res)
        self.assertIn("құжаттар", res[0]["question"])

    def test_finds_relevant_answer_russian(self):
        res = service.search(self.conn, "стоимость общежития")
        self.assertTrue(res)
        self.assertEqual(res[0]["category"], "Жатақхана")

    def test_results_sorted_and_limited(self):
        res = service.search(self.conn, "оқу ақысы төлеу", limit=2)
        self.assertLessEqual(len(res), 2)
        scores = [r["score"] for r in res]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_nonsense_returns_empty(self):
        self.assertEqual(service.search(self.conn, "xyzqwv асдфгх"), [])

    def test_only_stopwords_returns_empty(self):
        self.assertEqual(service.search(self.conn, "қалай және"), [])

    def test_empty_query_rejected(self):
        with self.assertRaises(service.ValidationError):
            service.search(self.conn, "   ")

    def test_too_long_query_rejected(self):
        with self.assertRaises(service.ValidationError):
            service.search(self.conn, "а" * (service.MAX_QUERY_LEN + 1))

    def test_non_string_query_rejected(self):
        with self.assertRaises(service.ValidationError):
            service.search(self.conn, None)

    def test_sql_injection_text_is_harmless(self):
        service.ask(self.conn, "'; DROP TABLE faq; --")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM faq").fetchone()[0], SEED_COUNT)


class AskLogTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.load_seed()

    def test_answered_query_is_logged(self):
        out = service.ask(self.conn, "грант қалай алуға болады")
        self.assertTrue(out["answered"])
        row = self.conn.execute("SELECT * FROM query_log").fetchone()
        self.assertEqual(row["answered"], 1)
        self.assertIsNotNone(row["matched_faq_id"])

    def test_unanswered_query_is_logged(self):
        out = service.ask(self.conn, "xyzqwv")
        self.assertFalse(out["answered"])
        row = self.conn.execute("SELECT * FROM query_log").fetchone()
        self.assertEqual((row["answered"], row["matched_faq_id"], row["score"]), (0, None, 0.0))

    def test_invalid_query_not_logged(self):
        with self.assertRaises(service.ValidationError):
            service.ask(self.conn, "")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM query_log").fetchone()[0], 0)

    def test_get_log_filters(self):
        self.conn.executemany(
            "INSERT INTO query_log (query_text, matched_faq_id, score, answered, created_at) "
            "VALUES (?, NULL, 0, ?, ?)",
            [("a", 1, "2026-01-01T10:00:00"), ("b", 0, "2026-01-02T10:00:00"), ("c", 0, "2026-01-03T10:00:00")],
        )
        self.conn.commit()
        self.assertEqual([e["query_text"] for e in service.get_log(self.conn)], ["c", "b", "a"])
        self.assertEqual([e["query_text"] for e in service.get_log(self.conn, only_unanswered=True)], ["c", "b"])
        got = service.get_log(self.conn, date_from="2026-01-02", date_to="2026-01-02")
        self.assertEqual([e["query_text"] for e in got], ["b"])

    def test_get_log_bad_dates(self):
        with self.assertRaises(service.ValidationError):
            service.get_log(self.conn, date_from="02.01.2026")
        with self.assertRaises(service.ValidationError):
            service.get_log(self.conn, date_from="2026-02-01", date_to="2026-01-01")

    def test_log_stats(self):
        service.ask(self.conn, "грант")
        service.ask(self.conn, "xyzqwv")
        self.assertEqual(service.log_stats(self.conn), {"total": 2, "answered": 1, "unanswered": 1})


class CrudTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.cat = service.create_category(self.conn, "Тест")

    def test_create_category_duplicate(self):
        with self.assertRaises(service.ValidationError):
            service.create_category(self.conn, "Тест")

    def test_create_category_empty(self):
        with self.assertRaises(service.ValidationError):
            service.create_category(self.conn, "  ")

    def test_faq_crud_cycle(self):
        fid = service.create_faq(self.conn, self.cat, "Сұрақ?", "Жауап.", "кілт")
        self.assertEqual(service.get_faq(self.conn, fid)["answer"], "Жауап.")
        service.update_faq(self.conn, fid, self.cat, "Жаңа сұрақ?", "Жаңа жауап.", "")
        self.assertEqual(service.get_faq(self.conn, fid)["question"], "Жаңа сұрақ?")
        service.delete_faq(self.conn, fid)
        with self.assertRaises(service.NotFoundError):
            service.get_faq(self.conn, fid)

    def test_faq_validation(self):
        with self.assertRaises(service.ValidationError):
            service.create_faq(self.conn, self.cat, "", "Жауап")
        with self.assertRaises(service.ValidationError):
            service.create_faq(self.conn, self.cat, "Сұрақ", "")
        with self.assertRaises(service.ValidationError):
            service.create_faq(self.conn, 999, "Сұрақ", "Жауап")
        with self.assertRaises(service.ValidationError):
            service.create_faq(self.conn, self.cat, "с" * 301, "Жауап")

    def test_delete_and_update_missing(self):
        with self.assertRaises(service.NotFoundError):
            service.delete_faq(self.conn, 12345)
        with self.assertRaises(service.NotFoundError):
            service.update_faq(self.conn, 12345, self.cat, "q", "a")

    def test_delete_category_rules(self):
        fid = service.create_faq(self.conn, self.cat, "Сұрақ", "Жауап")
        with self.assertRaises(service.ValidationError):
            service.delete_category(self.conn, self.cat)
        service.delete_faq(self.conn, fid)
        service.delete_category(self.conn, self.cat)
        with self.assertRaises(service.NotFoundError):
            service.delete_category(self.conn, self.cat)

    def test_deleting_faq_keeps_log_entry(self):
        fid = service.create_faq(self.conn, self.cat, "Гранттар туралы", "Жауап", "грант")
        service.ask(self.conn, "грант")
        service.delete_faq(self.conn, fid)
        row = self.conn.execute("SELECT matched_faq_id FROM query_log").fetchone()
        self.assertIsNone(row["matched_faq_id"])

    def test_list_faq_filters_case_insensitive(self):
        service.create_faq(self.conn, self.cat, "Жатақхана бар ма?", "Иә", "ЖАТАҚХАНА")
        service.create_faq(self.conn, self.cat, "Грант қалай?", "Конкурс")
        self.assertEqual(len(service.list_faq(self.conn, text="жатақхана")), 1)
        self.assertEqual(len(service.list_faq(self.conn, category_id=self.cat)), 2)
        self.assertEqual(len(service.list_faq(self.conn, category_id=999)), 0)


class AdminTests(DbTestCase):
    def test_create_and_authenticate(self):
        service.create_admin(self.conn, "admin", "strongpass1")
        self.assertEqual(service.authenticate(self.conn, "admin", "strongpass1")["username"], "admin")

    def test_password_is_hashed(self):
        service.create_admin(self.conn, "admin", "strongpass1")
        stored = self.conn.execute("SELECT password_hash FROM admins").fetchone()[0]
        self.assertNotIn("strongpass1", stored)
        self.assertTrue(stored.startswith("pbkdf2:sha256"))

    def test_wrong_credentials(self):
        service.create_admin(self.conn, "admin", "strongpass1")
        self.assertIsNone(service.authenticate(self.conn, "admin", "wrong"))
        self.assertIsNone(service.authenticate(self.conn, "nobody", "strongpass1"))

    def test_admin_validation(self):
        with self.assertRaises(service.ValidationError):
            service.create_admin(self.conn, "ab", "strongpass1")
        with self.assertRaises(service.ValidationError):
            service.create_admin(self.conn, "admin", "short")
        service.create_admin(self.conn, "admin", "strongpass1")
        with self.assertRaises(service.ValidationError):
            service.create_admin(self.conn, "admin", "strongpass2")
        self.assertEqual(service.admin_count(self.conn), 1)


class SuggestTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.load_seed()

    def test_prefix_suggestion_finds_question(self):
        res = service.suggest(self.conn, "құж")
        self.assertTrue(res)
        self.assertTrue(any("құжат" in r["question"].lower() for r in res))

    def test_suggestions_limited_and_shaped(self):
        res = service.suggest(self.conn, "оқу", limit=3)
        self.assertLessEqual(len(res), 3)
        for r in res:
            self.assertEqual(set(r), {"faq_id", "question", "category", "icon"})

    def test_russian_prefix(self):
        res = service.suggest(self.conn, "общеж")
        self.assertTrue(res)
        self.assertEqual(res[0]["category"], "Жатақхана")

    def test_nonsense_gives_no_suggestions(self):
        self.assertEqual(service.suggest(self.conn, "zzzzqqq"), [])

    def test_empty_gives_popular_from_different_categories(self):
        res = service.suggest(self.conn, "")
        self.assertEqual(len(res), service.SUGGEST_LIMIT)
        self.assertEqual(len({r["category"] for r in res}), service.SUGGEST_LIMIT)

    def test_suggest_does_not_log(self):
        service.suggest(self.conn, "құжат")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM query_log").fetchone()[0], 0)

    def test_very_long_input_is_cut(self):
        service.suggest(self.conn, "а" * 5000)

    def test_popular_prefers_frequently_found(self):
        for _ in range(3):
            service.ask(self.conn, "жатақхана ақысы қанша")
        top = service.popular_faq(self.conn, 3)[0]
        self.assertEqual(top["category"], "Жатақхана")

    def test_related_excludes_self(self):
        rel = service.related_faq(self.conn, 1)
        self.assertTrue(rel)
        self.assertNotIn(1, [r["faq_id"] for r in rel])

    def test_search_quality_on_sample_questions(self):
        cases = {
            "қандай құжаттар керек": "Құжат тапсыру",
            "грант қалай алуға болады": "Грант және оқу ақысы",
            "общежитие стоимость": "Жатақхана",
            "кітапхана жұмыс уақыты": "Студенттік өмір",
            "практика қалай табуға болады": "Практика және жұмыс",
            "wifi": "Онлайн қызметтер",
            "психолог": "Әлеуметтік қолдау",
        }
        for question, category in cases.items():
            res = service.search(self.conn, question)
            self.assertTrue(res, question)
            self.assertEqual(res[0]["category"], category, question)


class DashboardTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.load_seed()

    def test_empty_dashboard(self):
        d = service.dashboard(self.conn)
        self.assertEqual(d["stats"]["total"], 0)
        self.assertEqual(d["answer_rate"], 0)
        self.assertEqual(len(d["daily"]), 7)
        self.assertEqual(d["top_unanswered"], [])

    def test_dashboard_counts(self):
        service.ask(self.conn, "грант")
        service.ask(self.conn, "xyzqwv")
        service.ask(self.conn, "xyzqwv")
        d = service.dashboard(self.conn)
        self.assertEqual(d["stats"]["total"], 3)
        self.assertEqual(d["answer_rate"], 33)
        self.assertEqual(d["top_unanswered"][0], {"query_text": "xyzqwv", "n": 2})
        self.assertEqual(d["daily"][-1]["n"], 3)
        self.assertEqual(d["faq_count"], SEED_COUNT)
        self.assertEqual(len(d["top_faq"]), 1)

    def test_dashboard_removes_authored_question_from_queue_and_keeps_history(self):
        question = "Шын мәнінде кімге хабарласамыз?"
        service.ask(self.conn, question)
        self.assertEqual(service.dashboard(self.conn)["top_unanswered"][0]["query_text"], question)

        service.create_faq(self.conn, 1, question.lower(), "Қабылдау бөліміне хабарласыңыз.", "")

        dashboard = service.dashboard(self.conn)
        self.assertEqual(dashboard["top_unanswered"], [])
        self.assertEqual(dashboard["stats"]["unanswered"], 1)


class CategoryIconTests(DbTestCase):
    def test_default_icon_and_custom_icon(self):
        a = service.create_category(self.conn, "Бір")
        b = service.create_category(self.conn, "Екі", "🚀")
        self.assertEqual(service.get_category(self.conn, a)["icon"], service.DEFAULT_ICON)
        self.assertEqual(service.get_category(self.conn, b)["icon"], "🚀")
        self.assertEqual([c["icon"] for c in service.list_categories(self.conn)], [service.DEFAULT_ICON, "🚀"])

    def test_icon_too_long(self):
        with self.assertRaises(service.ValidationError):
            service.create_category(self.conn, "Үш", "x" * 20)


class ChangePasswordTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.admin_id = service.create_admin(self.conn, "admin", "oldpass123")

    def test_change_password_success(self):
        service.change_password(self.conn, self.admin_id, "oldpass123", "newpass456", "newpass456")
        self.assertIsNone(service.authenticate(self.conn, "admin", "oldpass123"))
        self.assertIsNotNone(service.authenticate(self.conn, "admin", "newpass456"))

    def test_change_password_rejects_bad_input(self):
        cases = [
            ("wrong", "newpass456", "newpass456"),  # ескі құпия сөз қате
            ("oldpass123", "short", "short"),  # тым қысқа
            ("oldpass123", "newpass456", "other789"),  # сәйкес емес
            ("oldpass123", "oldpass123", "oldpass123"),  # ескісімен бірдей
        ]
        for old, new, repeat in cases:
            with self.assertRaises(service.ValidationError):
                service.change_password(self.conn, self.admin_id, old, new, repeat)
        self.assertIsNotNone(service.authenticate(self.conn, "admin", "oldpass123"))

    def test_dashboard_bar_heights_are_css_steps(self):
        service.ask(self.conn, "xyzqwv")
        for day in service.dashboard(self.conn)["daily"]:
            self.assertIn(day["h"], range(0, 101, 5))
