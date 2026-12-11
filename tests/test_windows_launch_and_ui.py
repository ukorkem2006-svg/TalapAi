"""Регрессии запуска Windows и доступности навигации."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class WindowsLaunchTests(unittest.TestCase):
    def test_all_windows_entrypoints_are_present(self):
        actual_names = {path.name for path in ROOT.iterdir()}
        for name in ("START_HERE.bat", "START_ADMIN.bat", "start.bat"):
            with self.subTest(name=name):
                self.assertIn(name, actual_names)
        self.assertNotIn("start_admin.bat", actual_names)

    def test_admin_entrypoint_opens_login(self):
        admin = (ROOT / "START_ADMIN.bat").read_text(encoding="utf-8")
        self.assertIn("OPEN_PATH=/admin/login", admin)
        self.assertIn('call "%~dp0start.bat"', admin)

    def test_windows_readme_explains_requirements_directory(self):
        readme = (ROOT / "README_WINDOWS_RU.txt").read_text(encoding="utf-8")
        self.assertIn("py -m pip install -r requirements.txt", readme)
        self.assertIn("START_HERE.bat", readme)


class UiRegressionTests(unittest.TestCase):
    def test_mobile_menu_can_be_toggled(self):
        template = (ROOT / "app/templates/base.html").read_text(encoding="utf-8")
        js = (ROOT / "app/static/app.js").read_text(encoding="utf-8")
        self.assertIn('aria-controls="site-nav"', template)
        self.assertIn('aria-expanded="false"', template)
        self.assertIn('document.documentElement.classList.add("js-nav")', js)
        self.assertIn('navLinks.classList.toggle("is-open", opening)', js)

    def test_chat_autoscroll_and_touch_suggestions(self):
        js = (ROOT / "app/static/app.js").read_text(encoding="utf-8")
        self.assertIn("chatWindow.scrollTop = chatWindow.scrollHeight", js)
        self.assertIn('li.addEventListener("pointerdown"', js)


if __name__ == "__main__":
    unittest.main()
