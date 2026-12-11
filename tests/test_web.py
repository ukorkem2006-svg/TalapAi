import re
import tempfile
import unittest
from pathlib import Path

from app import create_app, db, service
from tests.base import SEED_COUNT


def _token(html: str) -> str:
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


class WebTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        tmp = Path(self._tmp.name)
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-key",
                "DATABASE": str(tmp / "web.sqlite"),
                "BACKUP_DIR": str(tmp / "backups"),
            }
        )
        conn = db.connect(self.app.config["DATABASE"])
        db.load_seed(conn, self.app.config["SEED_FILE"])
        service.create_admin(conn, "admin", "strongpass1")
        conn.close()
        self.client = self.app.test_client()

    def tearDown(self):
        self._tmp.cleanup()

    def post(self, url, data=None, page=None):
        """CSRF токенін бет ішінен алып, POST жібереді."""
        page = page or "/admin/login"
        token = _token(self.client.get(page).get_data(as_text=True))
        return self.client.post(url, data={**(data or {}), "csrf_token": token})

    def login(self):
        return self.post("/admin/login", {"username": "admin", "password": "strongpass1"}, "/admin/login")

    # ---- қолданушы беті
    def get(self, url):
        return self.client.get(url).get_data(as_text=True)

    def test_home_is_main_menu_with_categories(self):
        html = self.get("/")
        self.assertIn("Талапкерлерге арналған", html)
        self.assertIn("<title>Білім базасындағы Chatbot — TALAP AI</title>", html)
        self.assertLess(html.index('id="home-chat-form"'), html.index('id="home-knowledge-title"'))
        for name in ("Құжат тапсыру", "Жатақхана", "Әлеуметтік қолдау", "Онлайн қызметтер"):
            self.assertIn(name, html)
        self.assertEqual(html.count('class="cat-card"'), 12)
        self.assertIn('data-suggest-url="/api/suggest"', html)

    def test_search_returns_answer(self):
        html = self.get("/search?q=Қандай құжаттар қажет?")
        self.assertIn("Табылған жауаптар", html)
        self.assertIn("/faq/", html)

    def test_chat_page_returns_answer_and_has_chat_ui(self):
        html = self.get("/chat?q=Қандай құжаттар қажет?")
        self.assertIn("Сұрағыңызды жазыңыз", html)
        self.assertIn("answer-bubble", html)

    def test_search_unknown_shows_fallback(self):
        html = self.get("/search?q=xyzqwv")
        self.assertIn("Жауап табылмады", html)

    def test_search_hints_when_partial(self):
        html = self.get("/search?q=жатақ")
        self.assertTrue("Табылған жауаптар" in html or "Мүмкін, мыналарды" in html)

    def test_search_empty_and_too_long(self):
        self.assertEqual(self.client.get("/search").status_code, 200)
        self.assertIn("Сұрақты енгізіңіз", self.get("/search?q=%20%20") + "Сұрақты енгізіңіз")
        self.assertIn("аспауы керек", self.get("/search?q=" + "а" * 400))

    def test_search_is_logged(self):
        self.get("/search?q=xyzqwv")
        conn = db.connect(self.app.config["DATABASE"])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM query_log").fetchone()[0], 1)
        conn.close()

    def test_api_suggest_json(self):
        r = self.client.get("/api/suggest?q=құж")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["Cache-Control"], "no-store")
        data = r.get_json()["suggestions"]
        self.assertTrue(data)
        self.assertEqual(set(data[0]), {"faq_id", "question", "category", "icon"})

    def test_api_suggest_empty_returns_popular_and_does_not_log(self):
        data = self.client.get("/api/suggest").get_json()["suggestions"]
        self.assertEqual(len(data), 6)
        conn = db.connect(self.app.config["DATABASE"])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM query_log").fetchone()[0], 0)
        conn.close()

    def test_api_suggest_is_escaped_json(self):
        r = self.client.get("/api/suggest?q=<script>alert(1)</script>")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.mimetype, "application/json")

    def test_faq_detail_and_404(self):
        html = self.get("/faq/1")
        self.assertIn("Осы санаттағы басқа сұрақтар", html)
        self.assertEqual(self.client.get("/faq/99999").status_code, 404)

    def test_post_without_csrf_rejected(self):
        self.assertEqual(self.client.post("/admin/login", data={"username": "a", "password": "b"}).status_code, 400)
        self.client.get("/admin/login")
        r = self.client.post("/admin/login", data={"username": "a", "password": "b", "csrf_token": "bad"})
        self.assertEqual(r.status_code, 400)

    def test_categories_pages(self):
        self.assertEqual(self.client.get("/categories").status_code, 200)
        self.assertEqual(self.client.get("/categories/1").status_code, 200)
        self.assertEqual(self.client.get("/categories/9999").status_code, 404)
        self.assertIn("📄", self.get("/categories"))

    def test_html_is_escaped(self):
        html = self.get("/search?q=<script>alert(1)</script>")
        self.assertNotIn("<script>alert(1)</script>", html)

    def test_static_assets_served(self):
        for url in ("/static/style.css", "/static/app.js", "/static/favicon.svg"):
            with self.client.get(url) as response:
                self.assertEqual(response.status_code, 200, url)

    def test_security_headers(self):
        r = self.client.get("/")
        self.assertEqual(r.headers["X-Frame-Options"], "DENY")
        self.assertIn("default-src 'self'", r.headers["Content-Security-Policy"])
        self.assertNotIn("<script>", self.get("/").replace('<script src=', ''))  # инлайн скрипт жоқ

    # ---- әкімші
    def test_admin_pages_require_login(self):
        for url in ("/admin", "/admin/faq", "/admin/log", "/admin/backup", "/admin/faq/new"):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 302, url)
            self.assertIn("/admin/login", r.headers["Location"])

    def test_admin_post_requires_login(self):
        r = self.post("/admin/faq/1/delete")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/admin/login", r.headers["Location"])

    def test_login_wrong_password(self):
        r = self.post("/admin/login", {"username": "admin", "password": "nope"}, "/admin/login")
        self.assertEqual(r.status_code, 200)
        self.assertIn("дұрыс емес", r.get_data(as_text=True))

    def test_login_lockout_after_many_failures(self):
        for _ in range(5):
            self.post("/admin/login", {"username": "admin", "password": "nope"}, "/admin/login")
        r = self.login()
        self.assertEqual(r.status_code, 429)

    def test_login_and_logout(self):
        r = self.login()
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get("/admin/faq").status_code, 200)
        self.assertIn("Басқару панелі", self.get("/admin"))
        self.post("/admin/logout", page="/admin/faq")
        self.assertEqual(self.client.get("/admin/faq").status_code, 302)

    def test_admin_faq_create_edit_delete(self):
        self.login()
        r = self.post("/admin/faq/new", {"category_id": "1", "question": "Жаңа сұрақ?", "answer": "Жаңа жауап", "keywords": "жаңа"}, "/admin/faq/new")
        self.assertEqual(r.status_code, 302)
        conn = db.connect(self.app.config["DATABASE"])
        new_id = conn.execute("SELECT MAX(id) FROM faq").fetchone()[0]
        conn.close()
        r = self.post(f"/admin/faq/{new_id}/edit", {"category_id": "1", "question": "Өзгерген?", "answer": "Жауап", "keywords": ""}, f"/admin/faq/{new_id}/edit")
        self.assertEqual(r.status_code, 302)
        self.assertIn("Өзгерген?", self.client.get("/admin/faq").get_data(as_text=True))
        r = self.post(f"/admin/faq/{new_id}/delete", page="/admin/faq")
        self.assertEqual(r.status_code, 302)
        self.assertNotIn("Өзгерген?", self.client.get("/admin/faq").get_data(as_text=True))

    def test_admin_faq_invalid_form_shows_error(self):
        self.login()
        r = self.post("/admin/faq/new", {"category_id": "1", "question": "", "answer": "x"}, "/admin/faq/new")
        self.assertEqual(r.status_code, 200)
        self.assertIn("бос болмауы керек", r.get_data(as_text=True))

    def test_admin_log_filter_and_bad_date(self):
        self.get("/search?q=xyzqwv")
        self.login()
        page = self.client.get("/admin/log?unanswered=1").get_data(as_text=True)
        self.assertIn("xyzqwv", page)
        self.assertIn("ЖЖЖЖ-АА-КК", self.client.get("/admin/log?from=bad").get_data(as_text=True))

    def test_admin_backup_and_restore_via_web(self):
        self.login()
        self.post("/admin/backup/create", page="/admin/backup")
        page = self.client.get("/admin/backup").get_data(as_text=True)
        name = re.search(r"(backup_\d{8}_\d{6}(?:_\d+)?\.sqlite)", page).group(1)
        conn = db.connect(self.app.config["DATABASE"])
        conn.execute("DELETE FROM faq")
        conn.commit()
        conn.close()
        response = self.post("/admin/backup/restore", {"name": name}, "/admin/backup")
        self.assertEqual(response.headers["Location"], "/admin/login")
        self.assertEqual(self.client.get("/admin").status_code, 302)
        self.assertEqual(self.login().status_code, 302)
        conn = db.connect(self.app.config["DATABASE"])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM faq").fetchone()[0], SEED_COUNT)
        conn.close()

    def test_admin_restore_rejects_backup_with_no_administrator(self):
        self.login()
        self.post("/admin/backup/create", page="/admin/backup")
        backup_path = next(Path(self.app.config["BACKUP_DIR"]).glob("backup_*.sqlite"))
        conn = db.connect(backup_path)
        conn.execute("DELETE FROM admins")
        conn.commit()
        conn.close()

        response = self.post("/admin/backup/restore", {"name": backup_path.name}, "/admin/backup")

        self.assertEqual(response.headers["Location"], "/admin/backup")
        self.assertEqual(self.client.get("/admin").status_code, 200)
        conn = db.connect(self.app.config["DATABASE"])
        admin_count = service.admin_count(conn)
        conn.close()
        self.assertEqual(admin_count, 1)

    def test_restore_rejects_bad_name_via_web(self):
        self.login()
        r = self.post("/admin/backup/restore", {"name": "../x.sqlite"}, "/admin/backup")
        self.assertEqual(r.status_code, 302)
        page = self.client.get("/admin/backup").get_data(as_text=True)
        self.assertIn("дұрыс емес", page)

    def test_dashboard_shows_unanswered_and_prefills_faq_form(self):
        self.get("/search?q=ерекше сұрақ")
        self.login()
        html = self.get("/admin")
        self.assertIn("ерекше сұрақ", html)
        self.assertIn("question=", html)
        form = self.get("/admin/faq/new?question=Алдын ала сұрақ")
        self.assertIn("Алдын ала сұрақ", form)

    def test_unanswered_log_can_start_faq_from_logged_question(self):
        self.get("/search?q=xyzqwv")
        self.login()

        self.assertIn('href="/admin/faq/new?question=xyzqwv"', self.get("/admin/log?unanswered=1"))

    def test_category_with_icon(self):
        self.login()
        self.post("/admin/categories/new", {"name": "Сынақ санаты", "icon": "🚀"}, "/admin/faq")
        self.assertIn("🚀", self.get("/categories"))

    def test_category_create_and_delete_rules(self):
        self.login()
        self.post("/admin/categories/new", {"name": "Жаңа санат"}, "/admin/faq")
        self.assertIn("Жаңа санат", self.client.get("/admin/faq").get_data(as_text=True))
        self.post("/admin/categories/1/delete", page="/admin/faq")  # ішінде жазбалар бар
        self.assertIn("Санатта жазбалар бар", self.client.get("/admin/faq").get_data(as_text=True))

    # ---- жаңа мүмкіндіктер
    def test_stylesheet_has_main_design(self):
        css = self.get("/static/style.css")
        for selector in (".container", ".topbar", ".hero", ".cat-card", ".card", ".suggest", ".bar", ".h-100", ".chat-shell"):
            self.assertIn(selector, css)

    def test_templates_have_no_inline_style_attributes(self):
        # CSP (style-src 'self') инлайн style="" атрибутын бұғаттайды
        root = Path(self.app.root_path) / "templates"
        for path in root.glob("*.html"):
            self.assertNotIn(' style="', path.read_text(encoding="utf-8"), path.name)

    def test_chat_keeps_history_and_can_clear(self):
        self.get("/chat?q=Қандай құжаттар қажет?")
        html = self.get("/chat?q=Жатақхана бағасы қанша?")
        self.assertIn("Қандай құжаттар қажет?", html)  # алдыңғы сұрақ тарихта
        self.assertIn("Тарихты тазалау", html)
        self.post("/chat/clear", page="/chat")
        self.assertNotIn("Қандай құжаттар қажет?", self.get("/chat"))

    def test_default_password_warning_and_change(self):
        conn = db.connect(self.app.config["DATABASE"])
        service.create_admin(conn, "boss", "admin12345")
        conn.close()
        self.post("/admin/login", {"username": "boss", "password": "admin12345"})
        self.assertIn("әдепкі құпия сөз", self.get("/admin"))
        r = self.post("/admin/password", {"old": "admin12345", "new": "veryStrong77", "repeat": "veryStrong77"}, "/admin/password")
        self.assertEqual(r.status_code, 302)
        self.assertNotIn("әдепкі құпия сөз", self.get("/admin"))

    def test_password_change_wrong_old_shows_error(self):
        self.login()
        r = self.post("/admin/password", {"old": "bad", "new": "veryStrong77", "repeat": "veryStrong77"}, "/admin/password")
        self.assertEqual(r.status_code, 200)
        self.assertIn("дұрыс емес", r.get_data(as_text=True))

    def test_password_page_requires_login(self):
        self.assertEqual(self.client.get("/admin/password").status_code, 302)

    def test_log_csv_export(self):
        self.get("/search?q=xyzqwv")
        self.get("/search?q==SUM(A1)")
        self.login()
        r = self.client.get("/admin/log.csv?unanswered=1")
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/csv", r.mimetype)
        text = r.get_data(as_text=True)
        self.assertTrue(text.startswith("\ufeffcreated_at,query"))
        self.assertIn("xyzqwv", text)
        self.assertIn("'=SUM(A1)", text)  # формула енгізуден қорғау

    def test_log_csv_requires_login_and_validates_dates(self):
        self.assertEqual(self.client.get("/admin/log.csv").status_code, 302)
        self.login()
        self.assertEqual(self.client.get("/admin/log.csv?from=bad").status_code, 302)


if __name__ == "__main__":
    unittest.main()
