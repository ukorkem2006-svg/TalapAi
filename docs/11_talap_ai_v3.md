# Вариант №12 — TALAP AI: реализация и тестирование

**Предмет проекта:** «Білім базасы бар үміткерлерге арналған чатбот көмекшісі». **Тип:** веб-приложение.
**Технологии:** Python/Flask, SQLite, Jinja2, ванильный JavaScript/CSS. Internet optional.

## Пользователи и сценарии

1. Абитуриент задаёт вопрос о поступлении. Система проверяет FAQ и возвращает ссылку на найденную запись; если уверенного результата нет, пытается найти выдержки во внешних источниках. Результат можно оценить.
2. Абитуриент просматривает тематики, список популярных вопросов, FAQ и историю своей беседы; может скачать переписку.
3. Администратор входит в панель, управляет категориями и FAQ, просматривает вопросы и реакции, экспортирует журналы, создаёт/загружает/восстанавливает резервные копии.

## Измеримые требования (ID → способ проверки)

| ID | Функция | Проверка |
| --- | --- | --- |
| FR-01 | Поиск вопроса по локальному FAQ | `tests/test_service.py`, `/search` |
| FR-02 | Чат предлагает локальный и автоматический режим | `tests/test_v3_features.py:test_local_chat_has_source_link_and_log`, `test_auto_local_does_not_hit_web_for_strong_answer` |
| FR-03 | При отсутствии локальных данных доступен внешний источник | `test_auto_fallback_to_web_if_not_found`, `test_explicit_internet_search_has_attribution` |
| FR-04 | Каждое обращение записывается в query_log | `test_local_chat_has_source_link_and_log` |
| FR-05 | Админ-панель ограничена проверкой входа | `tests/test_web.py`, `tests/test_v3_features.py` |
| FR-06 | Админ управляет FAQ и категориями, импортирует CSV | `tests/test_service.py`, `tests/test_importer.py` |
| FR-07 | Экспорт истории чата и очистка | `app/static/chat.js`, проверка в браузере |
| FR-08 | Оценки сообщений сохраняются и видны администратору | `test_feedback_and_admin_panel` |
| FR-09 | Создание и скачивание резервной копии | `test_backup_download_and_upload` |
| FR-10 | Проверка импортируемой копии и безопасное восстановление | `test_backup_invalid_rejected`, `tests/test_backup.py` |
| FR-11 | Нет фальшивых ответов при недоступном поиске или отсутствии ключа | `test_network_unavailable_is_not_fabricated`, `test_ai_requires_key` |
| FR-12 | Приложение доступно с мобильного браузера | Скриншоты `docs/screenshots` |

**NFR-01** — CSRF защищает POST, SQL запросы параметризованы, пароли хэшируются, проверяются пользовательские данные.
**NFR-02** — 120 начальных ответов в 12 категориях; кэш внешнего поиска 10 мин.
**NFR-03** — Python 3.10+, Windows/macOS/Linux, 0 внешних фронтенд-библиотек, Flask в `vendor`.
**NFR-04** — `tests/`, `README_WINDOWS_RU.txt`, инструкции и журнал изменений.

## Модель данных / ER

```mermaid
erDiagram
    categories ||--o{ faq : contains
    faq ||--o{ query_log : matches
    admins { integer id PK string username string password_hash }
    categories { integer id PK string name string icon }
    faq { integer id PK integer category_id FK string question string answer string keywords }
    query_log { integer id PK string query_text integer matched_faq_id FK float score bool answered string created_at string source }
    chat_feedback { integer id PK string question string source integer rating string created_at }
```

`chat_feedback` и `query_log` независимы по записи: оценка без учётной записи пользователя; нет фиктивной точной связи между вопросами на одинаковую тему. Важно: данные хранятся в SQLite, внешнее API используется только для извлечения фрагментов текста, а не меняет локальные FAQ.

## 3 уровня архитектуры

Браузер (Jinja2/JS/CSS) → Flask `app/web.py` → `app/service.py` и `app/external_search.py` → SQLite `app/db.py` / внешняя API. UI не выполняет SQL; сервер проверяет ввод, оформляет ответ и записывает журнал.

## Проверка качества

- `PYTHONPATH=vendor:. python -m pytest -q` — 136 тестов и 7 параметризованных подтестов пройдены в проверочной Linux-среде.
- `PYTHONPATH=vendor:. python -m pytest tests/test_service.py --cov=app.service --cov-report=term-missing -q` — 96% покрытия бизнес-логики.
- Проверен рендер страниц `/`, `/chat`, `/categories`, `/admin/login` при ширине desktop 1440 и mobile 390. Скриншоты приведены в `docs/screenshots`.
- Внешний сетевой API проверен на мок-ответах, а не фактическими сетевыми запросами.
- Windows 3.15.2 на пользовательском компьютере ещё требует запуска и проверки по инструкции.

## Что показать на защите

Открыть главный экран, перейти в чат, выбрать «Білім базасы» и задать вопрос, переключить на «Интернет» и показать ссылку-источник (если сеть доступна), нажать 👍, войти в админ-панель, показать журнал и статистику, сделать backup, скачать его и продемонстрировать восстановление.

**Осторожно с утверждениями:** ответы про сроки, цены, баллы и университеты — демонстрационные и должны быть сверены с официальными источниками перед защитой.
