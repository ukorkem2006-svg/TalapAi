"""Safe one-request Meta API smoke test. Never prints the key or generated text."""
from __future__ import annotations

import sys

from launcher import ensure_flask


def main() -> int:
    ensure_flask()
    from app import create_app
    from app.meta_api import MetaAPIError, answer

    app = create_app()
    key = app.config.get("META_API_KEY", "").strip()
    model = app.config.get("META_MODEL", "muse-spark-1.3")
    if not key:
        print("META_API_KEY табылмады. SETUP_META.bat арқылы жеке .env файлына кілтті орнатыңыз.")
        print("Тек сұраныс құрылымы тексерілді; нақты Meta AI байланысы тексерілген жоқ.")
        return 2
    try:
        result = answer(key, model, "Сәлем! Бір қысқа сөйлеммен қазақша амандас.", [], [])
    except MetaAPIError as error:
        print("Meta API жұмыс істемеді:", error.user_message)
        print("Кілт экранға шығарылған жоқ. HTTP/желі мәртебесін тексеріңіз.")
        return 1
    print("OK: Meta API нақты жауап қайтарды.")
    print("Модель:", model)
    print("Жауап ұзындығы:", len(result), "таңба (мәтін көрсетілмеді).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
