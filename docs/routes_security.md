# Веб маршруттар және қауіпсіздік

| Әдіс | URL | Қатынау |
|---|---|---|
| GET | `/` | Барлық пайдаланушы |
| GET | `/search?q=` | Барлық пайдаланушы |
| GET | `/api/suggest?q=` | Барлық пайдаланушы |
| GET | `/faq/<id>`, `/categories`, `/chat` | Барлық пайдаланушы |
| POST | `/chat/clear` | Барлық + CSRF |
| GET/POST | `/admin/login` | Барлық, POST rate-limit |
| GET | `/admin`, `/admin/faq`, `/admin/log`, `/admin/log.csv`, `/admin/backup` | Әкімші |
| GET/POST | `/admin/password` | Әкімші + CSRF |
| POST | `/admin/faq/new`, `/<id>/edit`, `/<id>/delete` | Әкімші + CSRF |
| POST | `/admin/faq/import` | Әкімші + CSRF + UTF-8/CSV validation |
| POST | `/admin/backup/create`, `/restore` | Әкімші + CSRF |

Қосымша тақырыптар: `Content-Security-Policy` (инлайн стиль/скрипт жоқ, `form-action 'self'`), `X-Frame-Options: DENY`, `Referrer-Policy`, `X-Content-Type-Options`. HTTPS астында `SESSION_COOKIE_SECURE=1`.

Барлық әкімші POST сұрауында сессиялық CSRF токені тексеріледі. Құпия сөз PBKDF2 арқылы хэштеледі. Jinja2 автоматты escaping қолданады. `SECRET_KEY` production-де орта айнымалысы арқылы берілуі тиіс.
