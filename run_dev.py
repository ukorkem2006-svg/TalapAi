"""Бір басумен іске қосылатын development server.

Windows-та START_HERE.bat немесе START_ADMIN.bat арқылы іске қосу ұсынылады.
"""
from __future__ import annotations

import os
import sys
import threading
import traceback
import webbrowser
from pathlib import Path


def _show_error(message: str) -> None:
    """Қатені консольде қалдырады, сондықтан терезе бірден жабылмайды."""
    print("\n" + "=" * 68)
    print("ҚОСЫМША ІСКЕ ҚОСЫЛМАДЫ")
    print(message)
    print("=" * 68)
    if os.name == "nt":
        input("Терезені жабу үшін Enter басыңыз...")


def main() -> int:
    """Қосымшаны дайындап, браузерде ашады."""
    if sys.version_info < (3, 9):
        _show_error("Python 3.9 немесе одан жоғары нұсқа қажет.")
        return 1
    try:
        import launcher

        launcher.ensure_flask()
        from app import create_app, db, service
        from app.bootstrap import DEFAULT_ADMIN, first_run_setup

        root = Path(__file__).resolve().parent
        db_file = root / "instance" / "chatbot.sqlite"
        first_run = not db_file.exists()
        app = create_app()
        if first_run_setup(app, first_run):
            print("Үлгі FAQ және әкімші жасалды.")

        # Ескі немесе қолмен жасалған базаға әкімші болмаған жағдайда
        # қауіпсіз жергілікті әдепкі әкімшіні қосамыз.
        conn = db.connect(app.config["DATABASE"])
        try:
            added = db.sync_seed(conn, app.config["SEED_FILE"])
            if added:
                print(f"Білім базасы толықтырылды: +{added} жаңа FAQ.")
            if service.admin_count(conn) == 0:
                service.create_admin(conn, *DEFAULT_ADMIN)
                print(f"Әкімші: {DEFAULT_ADMIN[0]} / {DEFAULT_ADMIN[1]}")
        finally:
            conn.close()

        start_path = os.environ.get("OPEN_PATH", "/")
        port = launcher.find_free_port(int(os.environ.get("PORT", "5050")))
        url = f"http://127.0.0.1:{port}{start_path}"
        if not os.environ.get("NO_BROWSER"):
            threading.Timer(1.0, lambda: webbrowser.open(url)).start()
        print(f"Қосымша ашылды: {url}")
        print("Тоқтату үшін осы терезеде Ctrl+C басыңыз.")
        app.run(
            host="127.0.0.1",
            port=port,
            debug=os.environ.get("FLASK_DEBUG") == "1",
        )
        return 0
    except KeyboardInterrupt:
        print("\nҚосымша тоқтатылды.")
        return 0
    except Exception:
        _show_error(traceback.format_exc())
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
