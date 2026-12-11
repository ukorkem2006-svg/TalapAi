"""Үміткерлерге арналған чатбот-көмекші: Flask қосымшасын жасау."""
from __future__ import annotations

import os
import secrets
from pathlib import Path

from flask import Flask

from app import db, service
from app.meta_api import DEFAULT_MODEL


def _meta_settings(path: Path) -> dict[str, str]:
    """.env ішінен Meta Model API параметрлерін оқиды. Орта айнымалылары басым."""
    values = {"META_API_KEY": "", "META_MODEL": "", "BRAVE_API_KEY": ""}
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        lines = []
    for line in lines:
        name, separator, value = line.partition("=")
        name = name.strip()
        if separator and name in values:
            value = value.strip()
            if len(value) >= 2 and value[0] in "\"'" and value[0] == value[-1]:
                value = value[1:-1]
            values[name] = value
    settings = {name: os.environ.get(name, value).strip() for name, value in values.items()}
    settings["META_MODEL"] = settings["META_MODEL"] or DEFAULT_MODEL
    return settings


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    base = Path(__file__).resolve().parent.parent
    app.config.update(
        # SECRET_KEY орта айнымалысынан алынады; жоқ болса, әр іске қосуда кездейсоқ жасалады
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        DATABASE=str(base / "instance" / "chatbot.sqlite"),
        BACKUP_DIR=str(base / "instance" / "backups"),
        SEED_FILE=str(base / "data" / "faq_seed.json"),
        **_meta_settings(base / ".env"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        # HTTPS астында: SESSION_COOKIE_SECURE=1
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE") == "1",
        MAX_CONTENT_LENGTH=1_000_000,
    )
    if test_config:
        app.config.update(test_config)

    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    conn = db.connect(app.config["DATABASE"])
    try:
        db.init_db(conn)
        username = os.environ.get("ADMIN_USERNAME")
        password = os.environ.get("ADMIN_PASSWORD")
        if username and password and service.admin_count(conn) == 0:
            service.create_admin(conn, username, password)
    finally:
        conn.close()

    from app import international, web

    app.register_blueprint(web.bp)
    app.register_blueprint(international.bp)

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "frame-src https://www.youtube-nocookie.com; frame-ancestors 'none'; "
            "form-action 'self'; base-uri 'none'; "
            "img-src 'self' data: https://korkyt.edu.kz https://www.google.com "
            "https://upload.wikimedia.org https://commons.wikimedia.org https://*.gstatic.com"
        )
        return response

    return app
