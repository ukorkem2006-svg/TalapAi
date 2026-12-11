# Орнату және құрастыру нұсқаулығы

Python 3.12 ұсынылады. PyCharm-да: Settings → Python Interpreter → Virtualenv (3.10+), сосын төмендегі командалар.

## Windows/macOS/Linux
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py init
python manage.py create-admin
python run_dev.py
```
Браузер: `http://127.0.0.1:5050`. Орта айнымалылары: `SECRET_KEY`, `PORT`, `FLASK_DEBUG`.

## Production
```bash
pip install gunicorn
SECRET_KEY='ұзын-кездейсоқ-мән' gunicorn 'app:create_app()'
```
Windows-та `waitress-serve --call app:create_app` қолдануға болады. Reverse proxy және HTTPS қосыңыз.

## Екінші платформа
Linux/macOS/Windows-та өзгеріссіз іске қосылады. Басқа серверге жоба мен `instance/` деректерін көшіріп, requirements орнатыңыз. Егер вебтен бөлек мобильді клиент қажет болса, Flask маршруттарына REST API қабатын қосу керек; қазіргі нұсқа responsive web ретінде телефон браузерінде жұмыс істейді.

## Қауіпсіздік тексерімі
CSRF токені, PBKDF2 пароль хэші, параметрленген SQL, жол traversal-дан қорғалған backup атауы, upload өлшем лимиті, XSS escaping және rate limit іске қосылған.
