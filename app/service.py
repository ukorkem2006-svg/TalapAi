"""Бизнес логикасы. Flask-қа тәуелсіз: тесттерді сервер іске қоспай орындауға болады."""
from __future__ import annotations

import re
import sqlite3
from datetime import date, datetime, timedelta

from werkzeug.security import check_password_hash, generate_password_hash

MAX_QUERY_LEN = 300
MAX_TEXT_LEN = 2000
MAX_NAME_LEN = 100
MIN_USERNAME_LEN = 3
MAX_USERNAME_LEN = 50
MIN_PASSWORD_LEN = 8
MIN_SCORE = 0.51  # осыдан төмен сәйкестік "табылмады" болып саналады
TOP_N = 3
STEM_LEN = 5  # қазақ тіліндегі жалғауларды қарапайым түрде кесу
W_KEYWORD, W_QUESTION, W_ANSWER = 1.0, 0.8, 0.3
MAX_LOG_LIMIT = 1000
DEFAULT_ICON = "📌"
MAX_ICON_LEN = 8
SUGGEST_LIMIT = 6
MAX_SUGGEST_LEN = 100

STOPWORDS = frozenset(
    ["және", "мен", "бен", "пен", "да", "де", "та", "те", "ма", "ме", "ба", "бе", "па", "пе", "ол", "бұл", "сол", "қалай", "қандай", "қайда", "қашан", "не", "неше", "үшін", "бар", "жоқ", "керек", "қажет", "туралы", "болады", "бола", "ма", "ме", "и", "в", "во", "на", "как", "что", "где", "для", "по", "с", "со", "к", "у", "о", "об", "а", "но", "или", "ли", "мне", "нужно", "можно", "это", "из", "от", "до", "за", "при", "ли", "ли"]
)


class ServiceError(Exception):
    """Базалық қате."""


class ValidationError(ServiceError):
    """Енгізілген деректер дұрыс емес."""


class NotFoundError(ServiceError):
    """Жазба табылмады."""


# ---------------------------------------------------------------- іздеу

def validate_query(text: object) -> str:
    """Сұрауды тексеріп, бос орындарын тазалайды."""
    if not isinstance(text, str):
        raise ValidationError("Сұрақ мәтін болуы керек.")
    cleaned = " ".join(text.split())
    if not cleaned:
        raise ValidationError("Сұрақты енгізіңіз.")
    if len(cleaned) > MAX_QUERY_LEN:
        raise ValidationError(f"Сұрақ {MAX_QUERY_LEN} таңбадан аспауы керек.")
    return cleaned


def tokenize(text: str) -> list[str]:
    """Мәтінді кіші әріпті сөздерге бөледі."""
    return re.findall(r"\w+", text.lower())


def stem(token: str) -> str:
    """Қарапайым түбір: алғашқы STEM_LEN әріп (жалғауларды елемейді)."""
    return token[:STEM_LEN]


def significant_stems(text: str) -> list[str]:
    """Тоқтау сөздерін алып тастап, бірегей түбірлер тізімін береді."""
    result: list[str] = []
    for token in tokenize(text):
        if token in STOPWORDS or len(token) < 2:
            continue
        s = stem(token)
        if s not in result:
            result.append(s)
    return result


def _score(query_stems: list[str], row: sqlite3.Row) -> float:
    keywords = set(significant_stems(row["keywords"]))
    question = set(significant_stems(row["question"]))
    answer = set(significant_stems(row["answer"]))
    total = 0.0
    for s in query_stems:
        if s in keywords:
            total += W_KEYWORD
        elif s in question:
            total += W_QUESTION
        elif s in answer:
            total += W_ANSWER
    return total / len(query_stems)


def search(conn: sqlite3.Connection, text: str, limit: int = TOP_N) -> list[dict]:
    """Ең сәйкес FAQ жазбаларын табады (ұпайы бойынша кему ретімен)."""
    query = validate_query(text)
    stems = significant_stems(query)
    if not stems:
        return []
    rows = conn.execute(
        "SELECT f.id, f.question, f.answer, f.keywords, c.name AS category "
        "FROM faq f JOIN categories c ON c.id = f.category_id"
    ).fetchall()
    full_question = tokenize(query)
    found = []
    exact_ids = set()
    for row in rows:
        exact = full_question == tokenize(row["question"])
        score = 1.0 if exact else _score(stems, row)
        if score >= MIN_SCORE:
            if exact:
                exact_ids.add(row["id"])
            found.append(
                {
                    "faq_id": row["id"],
                    "category": row["category"],
                    "question": row["question"],
                    "answer": row["answer"],
                    "score": round(score, 3),
                }
            )
    found.sort(key=lambda r: (-r["score"], r["faq_id"] not in exact_ids, r["faq_id"]))
    return found[: max(1, limit)]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def ask(conn: sqlite3.Connection, text: str) -> dict:
    """Сұраққа жауап іздейді және сұрауды журналға жазады."""
    query = validate_query(text)
    results = search(conn, query)
    best = results[0] if results else None
    cursor = conn.execute(
        "INSERT INTO query_log (query_text, matched_faq_id, score, answered, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (
            query,
            best["faq_id"] if best else None,
            best["score"] if best else 0.0,
            1 if best else 0,
            _now(),
        ),
    )
    conn.commit()
    return {"query": query, "answered": bool(best), "results": results, "log_id": cursor.lastrowid}


# ---------------------------------------------------- санаттар мен FAQ

def _clean(value: object, label: str, max_len: int, required: bool = True) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"«{label}» өрісі мәтін болуы керек.")
    cleaned = value.strip()
    if required and not cleaned:
        raise ValidationError(f"«{label}» өрісі бос болмауы керек.")
    if len(cleaned) > max_len:
        raise ValidationError(f"«{label}» өрісі {max_len} таңбадан аспауы керек.")
    return cleaned


def list_categories(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT c.id, c.name, c.icon, COUNT(f.id) AS faq_count "
        "FROM categories c LEFT JOIN faq f ON f.category_id = c.id "
        "GROUP BY c.id ORDER BY c.id"
    ).fetchall()
    result = [dict(r) for r in rows]
    for item in result:
        item["icon"] = item["icon"] or DEFAULT_ICON
    return result


def get_category(conn: sqlite3.Connection, category_id: int) -> dict:
    row = conn.execute(
        "SELECT id, name, icon FROM categories WHERE id = ?", (category_id,)
    ).fetchone()
    if row is None:
        raise NotFoundError("Санат табылмады.")
    result = dict(row)
    result["icon"] = result["icon"] or DEFAULT_ICON
    return result


def create_category(conn: sqlite3.Connection, name: str, icon: str = "") -> int:
    name = _clean(name, "Санат атауы", MAX_NAME_LEN)
    icon = _clean(icon, "Белгіше", MAX_ICON_LEN, required=False)
    try:
        cur = conn.execute("INSERT INTO categories (name, icon) VALUES (?, ?)", (name, icon))
    except sqlite3.IntegrityError:
        raise ValidationError("Мұндай санат бұрыннан бар.") from None
    conn.commit()
    return cur.lastrowid


def delete_category(conn: sqlite3.Connection, category_id: int) -> None:
    get_category(conn, category_id)
    used = conn.execute(
        "SELECT COUNT(*) FROM faq WHERE category_id = ?", (category_id,)
    ).fetchone()[0]
    if used:
        raise ValidationError("Санатта жазбалар бар, алдымен оларды жойыңыз.")
    conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    conn.commit()


def _check_faq_fields(conn, category_id, question, answer, keywords):
    try:
        get_category(conn, category_id)
    except NotFoundError:
        raise ValidationError("Санат табылмады.") from None
    return (
        _clean(question, "Сұрақ", MAX_QUERY_LEN),
        _clean(answer, "Жауап", MAX_TEXT_LEN),
        _clean(keywords, "Кілт сөздер", MAX_QUERY_LEN, required=False),
    )


def create_faq(
    conn,
    category_id: int,
    question: str,
    answer: str,
    keywords: str = "",
    commit: bool = True,
) -> int:
    question, answer, keywords = _check_faq_fields(conn, category_id, question, answer, keywords)
    cur = conn.execute(
        "INSERT INTO faq (category_id, question, answer, keywords) VALUES (?, ?, ?, ?)",
        (category_id, question, answer, keywords),
    )
    if commit:
        conn.commit()
    return cur.lastrowid


def update_faq(conn, faq_id: int, category_id: int, question: str, answer: str, keywords: str = "") -> None:
    get_faq(conn, faq_id)
    question, answer, keywords = _check_faq_fields(conn, category_id, question, answer, keywords)
    conn.execute(
        "UPDATE faq SET category_id = ?, question = ?, answer = ?, keywords = ? WHERE id = ?",
        (category_id, question, answer, keywords, faq_id),
    )
    conn.commit()


def delete_faq(conn: sqlite3.Connection, faq_id: int) -> None:
    get_faq(conn, faq_id)
    conn.execute("DELETE FROM faq WHERE id = ?", (faq_id,))
    conn.commit()


def get_faq(conn: sqlite3.Connection, faq_id: int) -> dict:
    row = conn.execute(
        "SELECT f.id, f.category_id, f.question, f.answer, f.keywords, c.name AS category "
        "FROM faq f JOIN categories c ON c.id = f.category_id WHERE f.id = ?",
        (faq_id,),
    ).fetchone()
    if row is None:
        raise NotFoundError("Жазба табылмады.")
    return dict(row)


def list_faq(conn: sqlite3.Connection, category_id: int | None = None, text: str | None = None) -> list[dict]:
    """FAQ тізімі: санат және мәтін бойынша сүзу (әріп регистрін ескермейді)."""
    sql = (
        "SELECT f.id, f.category_id, f.question, f.answer, f.keywords, c.name AS category "
        "FROM faq f JOIN categories c ON c.id = f.category_id"
    )
    params: list = []
    if category_id is not None:
        sql += " WHERE f.category_id = ?"
        params.append(category_id)
    sql += " ORDER BY f.id"
    rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    needle = (text or "").strip().casefold()
    if needle:
        rows = [
            r for r in rows
            if needle in f"{r['question']} {r['keywords']}".casefold()
        ]
    return rows


# ------------------------------------------------------------- журнал

def _parse_date(value: str | None, label: str) -> str | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        raise ValidationError(f"«{label}» күні ЖЖЖЖ-АА-КК пішімінде болуы керек.") from None


def get_log(conn, date_from: str | None = None, date_to: str | None = None,
            only_unanswered: bool = False, limit: int = 200) -> list[dict]:
    """Сұрау журналы (жаңасынан ескісіне қарай)."""
    start = _parse_date(date_from, "Басталу")
    end = _parse_date(date_to, "Аяқталу")
    if start and end and start > end:
        raise ValidationError("Басталу күні аяқталу күнінен кейін болмауы керек.")
    limit = max(1, min(int(limit), MAX_LOG_LIMIT))
    sql = (
        "SELECT l.id, l.query_text, l.score, l.answered, l.created_at, "
        "l.matched_faq_id, f.question AS matched_question "
        "FROM query_log l LEFT JOIN faq f ON f.id = l.matched_faq_id WHERE 1 = 1"
    )
    params: list = []
    if start:
        sql += " AND l.created_at >= ?"
        params.append(f"{start}T00:00:00")
    if end:
        sql += " AND l.created_at <= ?"
        params.append(f"{end}T23:59:59")
    if only_unanswered:
        sql += " AND l.answered = 0"
    sql += " ORDER BY l.created_at DESC, l.id DESC LIMIT ?"
    params.append(limit)
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def log_stats(conn: sqlite3.Connection) -> dict:
    total, answered = conn.execute(
        "SELECT COUNT(*), COALESCE(SUM(answered), 0) FROM query_log"
    ).fetchone()
    return {"total": total, "answered": answered, "unanswered": total - answered}


# ------------------------------------------------------------ әкімшілер

HASH_METHOD = "pbkdf2:sha256"  # scrypt кейбір Python құрастыруларында (мысалы, Apple Python) жоқ
_DUMMY_HASH = generate_password_hash("dummy-password-for-timing", method=HASH_METHOD)


def admin_count(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM admins").fetchone()[0]


def create_admin(conn: sqlite3.Connection, username: str, password: str) -> int:
    username = _clean(username, "Логин", MAX_USERNAME_LEN)
    if len(username) < MIN_USERNAME_LEN:
        raise ValidationError(f"Логин кемінде {MIN_USERNAME_LEN} таңба болуы керек.")
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LEN:
        raise ValidationError(f"Құпия сөз кемінде {MIN_PASSWORD_LEN} таңба болуы керек.")
    try:
        cur = conn.execute(
            "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
            (username, generate_password_hash(password, method=HASH_METHOD)),
        )
    except sqlite3.IntegrityError:
        raise ValidationError("Мұндай логин бұрыннан бар.") from None
    conn.commit()
    return cur.lastrowid


def authenticate(conn: sqlite3.Connection, username: str, password: str) -> dict | None:
    """Логин мен құпия сөзді тексереді. Сәтсіз болса None қайтарады."""
    row = conn.execute(
        "SELECT id, username, password_hash FROM admins WHERE username = ?",
        (str(username).strip(),),
    ).fetchone()
    if row is None:
        check_password_hash(_DUMMY_HASH, str(password))  # уақыт айырмасын азайту
        return None
    if not check_password_hash(row["password_hash"], str(password)):
        return None
    return {"id": row["id"], "username": row["username"]}


def verify_password(conn: sqlite3.Connection, admin_id: int, password: str) -> bool:
    """Көрсетілген құпия сөз осы әкімшінікі ме."""
    row = conn.execute("SELECT password_hash FROM admins WHERE id = ?", (admin_id,)).fetchone()
    return bool(row) and check_password_hash(row["password_hash"], str(password))


def change_password(conn: sqlite3.Connection, admin_id: int, old: str, new: str, repeat: str) -> None:
    """Әкімшінің құпия сөзін ауыстырады (ескісін тексереді)."""
    if not verify_password(conn, admin_id, old):
        raise ValidationError("Қазіргі құпия сөз дұрыс емес.")
    if not isinstance(new, str) or len(new) < MIN_PASSWORD_LEN:
        raise ValidationError(f"Жаңа құпия сөз кемінде {MIN_PASSWORD_LEN} таңба болуы керек.")
    if new != repeat:
        raise ValidationError("Жаңа құпия сөздер сәйкес емес.")
    if new == old:
        raise ValidationError("Жаңа құпия сөз ескісінен өзгеше болуы керек.")
    conn.execute(
        "UPDATE admins SET password_hash = ? WHERE id = ?",
        (generate_password_hash(new, method=HASH_METHOD), admin_id),
    )
    conn.commit()


# ------------------------------------------- подсказкалар, танымал, статистика

def _brief(row) -> dict:
    return {
        "faq_id": row["id"],
        "question": row["question"],
        "category": row["category"],
        "icon": row["icon"] or DEFAULT_ICON,
    }


def popular_faq(conn: sqlite3.Connection, limit: int = SUGGEST_LIMIT) -> list[dict]:
    """Танымал сұрақтар: жиі табылғандар, жетпесе әр санаттан бір-бірден."""
    rows = conn.execute(
        "SELECT f.id, f.question, c.name AS category, c.icon AS icon, COUNT(l.id) AS n "
        "FROM faq f JOIN categories c ON c.id = f.category_id "
        "JOIN query_log l ON l.matched_faq_id = f.id AND l.answered = 1 "
        "GROUP BY f.id ORDER BY n DESC, f.id LIMIT ?",
        (limit,),
    ).fetchall()
    chosen = [_brief(r) for r in rows]
    seen = {c["faq_id"] for c in chosen}
    if len(chosen) < limit:
        queues: dict[int, list] = {}
        for r in conn.execute(
            "SELECT f.id, f.question, f.category_id, c.name AS category, c.icon AS icon "
            "FROM faq f JOIN categories c ON c.id = f.category_id ORDER BY f.category_id, f.id"
        ):
            queues.setdefault(r["category_id"], []).append(r)
        while len(chosen) < limit and any(queues.values()):
            for queue in queues.values():
                while queue and queue[0]["id"] in seen:
                    queue.pop(0)
                if queue and len(chosen) < limit:
                    row = queue.pop(0)
                    seen.add(row["id"])
                    chosen.append(_brief(row))
    return chosen


def suggest(conn: sqlite3.Connection, text: str, limit: int = SUGGEST_LIMIT) -> list[dict]:
    """Іздеу жолына арналған подсказкалар (сөздің басы бойынша). Журналға жазылмайды."""
    text = " ".join(str(text or "").split())[:MAX_SUGGEST_LEN]
    if not text:
        return popular_faq(conn, limit)
    all_tokens = tokenize(text)
    tokens = [t for t in all_tokens if t not in STOPWORDS] or all_tokens
    if not tokens:
        return []
    needle = text.casefold()
    rows = conn.execute(
        "SELECT f.id, f.question, f.keywords, c.name AS category, c.icon AS icon "
        "FROM faq f JOIN categories c ON c.id = f.category_id"
    ).fetchall()
    ranked = []
    for row in rows:
        words = tokenize(f"{row['question']} {row['keywords']}")
        matched = sum(
            1
            for t in tokens
            if any(w.startswith(t) or (len(t) >= STEM_LEN and w.startswith(t[:STEM_LEN])) for w in words)
        )
        ratio = matched / len(tokens)
        if needle in row["question"].casefold():
            rank = 3.0 + ratio
        elif ratio >= 0.5:
            rank = ratio
        else:
            continue
        ranked.append((-rank, row["id"], row))
    ranked.sort(key=lambda r: (r[0], r[1]))
    return [_brief(r[2]) for r in ranked[: max(1, limit)]]


def related_faq(conn: sqlite3.Connection, faq_id: int, limit: int = 4) -> list[dict]:
    """Сол санаттағы басқа сұрақтар."""
    rows = conn.execute(
        "SELECT f.id, f.question, c.name AS category, c.icon AS icon "
        "FROM faq f JOIN categories c ON c.id = f.category_id "
        "WHERE f.category_id = (SELECT category_id FROM faq WHERE id = ?) AND f.id != ? "
        "ORDER BY f.id LIMIT ?",
        (faq_id, faq_id, limit),
    ).fetchall()
    return [_brief(r) for r in rows]


def dashboard(conn: sqlite3.Connection, days: int = 7, today: date | None = None) -> dict:
    """Әкімші панеліне арналған статистика."""
    stats = log_stats(conn)
    rate = round(100 * stats["answered"] / stats["total"]) if stats["total"] else 0
    today = today or date.today()
    first_day = today - timedelta(days=days - 1)
    counts = dict(
        conn.execute(
            "SELECT substr(created_at, 1, 10) AS d, COUNT(*) FROM query_log "
            "WHERE created_at >= ? GROUP BY d",
            (f"{first_day.isoformat()}T00:00:00",),
        ).fetchall()
    )
    daily = []
    for offset in range(days):
        day = first_day + timedelta(days=offset)
        daily.append({"day": day.strftime("%d.%m"), "n": counts.get(day.isoformat(), 0)})
    peak = max((d["n"] for d in daily), default=0)
    for d in daily:
        d["pct"] = round(100 * d["n"] / peak) if peak else 0
        d["h"] = 5 * round(d["pct"] / 5)  # CSS класы үшін (h-0 … h-100)
    existing_questions = {row[0].casefold() for row in conn.execute("SELECT question FROM faq")}
    unanswered = conn.execute(
        "SELECT query_text, COUNT(*) AS n FROM query_log WHERE answered = 0 "
        "GROUP BY query_text ORDER BY n DESC, MAX(created_at) DESC, query_text"
    )
    top_unanswered = []
    for row in unanswered:
        if row["query_text"].casefold() not in existing_questions:
            top_unanswered.append(dict(row))
            if len(top_unanswered) == 10:
                break
    top_faq = [
        dict(r)
        for r in conn.execute(
            "SELECT f.id, f.question, COUNT(*) AS n FROM query_log l "
            "JOIN faq f ON f.id = l.matched_faq_id WHERE l.answered = 1 "
            "GROUP BY f.id ORDER BY n DESC, f.id LIMIT 5"
        )
    ]
    return {
        "faq_count": conn.execute("SELECT COUNT(*) FROM faq").fetchone()[0],
        "category_count": conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0],
        "stats": stats,
        "answer_rate": rate,
        "daily": daily,
        "top_unanswered": top_unanswered,
        "top_faq": top_faq,
    }


# ---------------------------------------------------- chat feedback / quality

def rate_chat_response(conn: sqlite3.Connection, question: str, source: str, rating: int) -> int:
    """Persist an anonymous +/- vote. No IP or account details collected."""
    clean_question = validate_query(question)
    if rating not in (-1, 1) or source not in ("faq", "wikipedia", "web", "ai", "chat", "guide", "university", "none"):
        raise ValidationError("Бағалау деректері дұрыс емес.")
    cur = conn.execute(
        "INSERT INTO chat_feedback (question, source, rating, created_at) VALUES (?, ?, ?, ?)",
        (clean_question, source, rating, _now()),
    )
    conn.commit()
    return cur.lastrowid


def feedback_stats(conn: sqlite3.Connection) -> dict:
    stats = conn.execute(
        "SELECT COUNT(*) total, SUM(CASE WHEN rating=1 THEN 1 ELSE 0 END) positive "
        "FROM chat_feedback"
    ).fetchone()
    rows = conn.execute(
        "SELECT question, source, rating, created_at FROM chat_feedback ORDER BY id DESC LIMIT 15"
    ).fetchall()
    return {"total": stats["total"], "positive": stats["positive"] or 0,
            "recent": [dict(row) for row in rows]}
