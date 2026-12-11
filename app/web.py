"""Веб-интерфейс: тек енгізуді қабылдап, нәтижені көрсетеді. Логика service.py ішінде."""
from __future__ import annotations

import csv
import hmac
import io
import secrets
import time
from functools import wraps

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    send_file,
    url_for,
)

from app import admissions, backup, chat_knowledge, conversation, db, external_search, grant_quiz, importer, meta_api, orientation, service, universities
from app.bootstrap import DEFAULT_ADMIN

bp = Blueprint("main", __name__)

LOGIN_MAX_ATTEMPTS = 5
LOGIN_WINDOW_SECONDS = 300
CHAT_HISTORY = 6


# ------------------------------------------------------------ көмекшілер

def get_db():
    if "db" not in g:
        g.db = db.connect(current_app.config["DATABASE"])
    return g.db


def close_db() -> None:
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


@bp.teardown_request
def _teardown(exc=None):
    close_db()


def _csrf_token() -> str:
    token = session.get("_csrf")
    if not token:
        token = secrets.token_hex(16)
        session["_csrf"] = token
    return token


@bp.app_context_processor
def _inject():
    return {"csrf_token": _csrf_token, "is_admin": bool(session.get("admin_id"))}


@bp.before_request
def _check_csrf():
    if request.method == "POST":
        sent = request.headers.get("X-CSRFToken", "") if request.is_json else request.form.get("csrf_token", "")
        expected = session.get("_csrf", "")
        if not expected or not hmac.compare_digest(sent, expected):
            abort(400)


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("admin_id"):
            return redirect(url_for("main.admin_login"))
        return view(*args, **kwargs)

    return wrapper


@bp.errorhandler(400)
def _bad_request(_e):
    if request.endpoint in ("main.api_chat", "main.api_feedback"):
        return jsonify({"error": "Сұраныс дұрыс емес немесе мерзімі өтті. Бетті жаңартып көріңіз."}), 400
    return render_template("error.html", code=400, message="Сұраныс дұрыс емес немесе мерзімі өтті. Бетті жаңартып көріңіз."), 400


@bp.errorhandler(404)
def _not_found(_e):
    return render_template("error.html", code=404, message="Бет табылмады."), 404


# -------------------------------------------------------- қолданушы беттері

@bp.get("/")
def index():
    conn = get_db()
    categories = service.list_categories(conn)
    return render_template(
        "index.html",
        q="",
        categories=categories,
        category_ids={category["name"]: category["id"] for category in categories},
        popular=service.popular_faq(conn, 6),
        faq_total=sum(c["faq_count"] for c in categories),
        guides=admissions.GUIDES,
        featured_university=universities.BY_SLUG["korkyt-ata"],
        universities=universities.UNIVERSITIES,
        orientation_total=len(orientation.ACTIVITIES),
    )


@bp.get("/guides")
def guides_index():
    return render_template("guides.html", guides=admissions.GUIDES)


@bp.get("/guides/<slug>")
def guide_detail(slug: str):
    guide = admissions.BY_SLUG.get(slug)
    if guide is None:
        abort(404)
    return render_template("guide_detail.html", guide=guide, guides=admissions.GUIDES)


@bp.get("/universities")
def universities_index():
    """Grounded university directory, client-side city/topic filters."""
    school_directions = {
        school["slug"]: [key for key, direction in orientation.DIRECTIONS.items()
                         if any(part.casefold() in area.casefold()
                                for part in direction["areas"] for area in school["areas"])]
        for school in universities.UNIVERSITIES
    }
    return render_template("universities.html", universities=universities.UNIVERSITIES,
                           directions=orientation.DIRECTIONS, school_directions=school_directions)


@bp.get("/universities/<slug>")
def university_detail(slug: str):
    university = universities.BY_SLUG.get(slug)
    if university is None:
        abort(404)
    return render_template("university_detail.html", university=university, universities=universities.UNIVERSITIES)


@bp.get("/universities/compare")
def university_compare():
    selected = list(dict.fromkeys(request.args.getlist("university")))
    schools = [universities.BY_SLUG[slug] for slug in selected if slug in universities.BY_SLUG]
    error = None
    if selected and (not 2 <= len(schools) <= 3 or len(schools) != len(selected)):
        error = "Каталогтан салыстыру үшін 2 немесе 3 университет таңдаңыз."
    pick = request.args.get("pick")
    return render_template(
        "university_compare.html", universities=universities.UNIVERSITIES,
        selected=selected or ([pick] if pick in universities.BY_SLUG else []),
        schools=schools if not error else [], error=error,
    ), 400 if error else 200


@bp.get("/planner")
def planner():
    return render_template("planner.html", universities=universities.UNIVERSITIES,
                           topics=admissions.PREPARATION_TOPICS)


@bp.get("/careers")
def careers():
    return render_template("careers.html", directions=orientation.DIRECTIONS,
                           activities=orientation.ACTIVITIES, trials=orientation.TRIALS)


@bp.get("/admission")
def admission():
    return render_template("admission.html", universities=universities.UNIVERSITIES,
                           topics=admissions.PREPARATION_TOPICS)


@bp.route("/admission/grant-quiz", methods=["GET", "POST"])
def grant_readiness():
    questions = grant_quiz.QUESTIONS
    choices = {}
    score = None
    incomplete = False
    if request.method == "POST":
        for number, question in enumerate(questions, start=1):
            selected = request.form.getlist(f"question-{number}")
            valid_values = [str(index) for index in range(len(question.options))]
            if len(selected) == 1 and selected[0] in valid_values:
                choices[number] = int(selected[0])
        incomplete = len(choices) != len(questions)
        if not incomplete:
            score = sum(choices[number] == question.correct for number, question in enumerate(questions, start=1))

    sources = admissions.BY_SLUG["grant"]["links"]
    return render_template("grant_quiz.html", questions=questions, choices=choices, score=score,
                           incomplete=incomplete, sources=sources), 422 if incomplete else 200


@bp.get("/play")
def play():
    """Educational, optional mini-games (no account or backend tracking)."""
    return render_template("play.html")


@bp.get("/search")
def search():
    conn = get_db()
    text = request.args.get("q", "")
    result = error = None
    hints: list = []
    if text.strip():
        try:
            result = service.ask(conn, text)
            if not result["answered"]:
                hints = service.suggest(conn, text)
        except service.ValidationError as exc:
            error = str(exc)
    return render_template(
        "search.html", q=text, result=result, error=error, hints=hints,
        popular=service.popular_faq(conn, 6),
    )


@bp.route("/chat", methods=["GET", "POST"])
def chat():
    """Чат стиліндегі FAQ көмекшісі. Соңғы сұрақтар сессияда сақталады."""
    api_key = current_app.config["META_API_KEY"]
    model = current_app.config["META_MODEL"] if api_key else None
    fields = request.form if request.method == "POST" else request.args
    use_muse = request.method == "POST" and fields.get("mode") == "muse"
    if use_muse and not model:
        abort(400)

    conn = get_db()
    text = fields.get("q", "")
    result = error = None
    ai_answer = ai_error = None
    history = list(session.get("chat", []))
    if use_muse:
        try:
            question = service.validate_query(text)
            matches = service.search(conn, question)
            try:
                ai_answer = meta_api.answer(api_key, model, question,
                                            [m for m in matches if m["score"] >= chat_knowledge.CONFIDENT_SCORE])
            except meta_api.MetaAPIError as exc:
                current_app.logger.warning("Meta Model API request failed: %s", exc)
                ai_error = exc.user_message
                result = {"query": question, "answered": bool(matches), "results": matches}
        except service.ValidationError as exc:
            error = str(exc)
    elif text.strip():
        try:
            result = service.ask(conn, text)
            if not history or history[-1] != result["query"]:
                history.append(result["query"])
            history = history[-CHAT_HISTORY:]
            session["chat"] = history
        except service.ValidationError as exc:
            error = str(exc)
    # алдыңғы сұрақтар: жауабы журналға қайта жазылмай көрсетіледі
    current = result["query"] if result and not use_muse else None
    turns = []
    for question in history:
        if question == current and question == history[-1]:
            continue
        found = service.search(conn, question, limit=1)
        turns.append({"q": question, "best": found[0] if found else None})
    html = render_template(
        "chat.html", q=text, result=result, error=error, turns=turns,
        muse_model=model, use_muse=use_muse, ai_answer=ai_answer, ai_error=ai_error,
    )
    if use_muse:
        return html, 200, {"Cache-Control": "no-store"}
    return html


@bp.post("/api/chat")
def api_chat():
    """JSON chat: searchable FAQ, free Wikipedia, optional Brave and Muse AI.

    Every answer has a visible provenance; no fake generated response.
    """
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Сұрау пішімі дұрыс емес."}), 400
    mode = payload.get("mode", "auto")
    if mode not in ("auto", "local", "web", "ai"):
        return jsonify({"error": "Белгісіз іздеу режимі."}), 400
    try:
        question = service.validate_query(payload.get("question", ""))
    except service.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    conn = get_db()
    local = service.ask(conn, question)  # record every question in the journal
    matches = local["results"]
    best = matches[0] if matches else None
    strong_matches = [item for item in matches if item["score"] >= chat_knowledge.CONFIDENT_SCORE]
    source = "none"
    sources = []
    answer = ""
    provider = ""
    status = "ok"
    follow_ups = []
    related_match = None
    ai_key = current_app.config.get("META_API_KEY", "")
    web_key = current_app.config.get("BRAVE_API_KEY", "")
    chat_history = conversation.clean_history(payload.get("history"))
    detail = mode in ("auto", "local") and chat_knowledge.wants_detail(question)
    previous = chat_knowledge.last_topic(chat_history)
    topic = previous if detail and previous else question
    guide = admissions.match(topic) if mode == "auto" else None
    mentioned_university = universities.match_question(question) if mode == "auto" else None
    current_details = admissions.current_details(question)
    grant_alternative = chat_knowledge.GRANT_ALTERNATIVES.get(" ".join(service.tokenize(question)))
    if mode == "auto" and not mentioned_university and admissions.FOLLOW_UP.search(question):
        if guide or current_details:
            mentioned_university = universities.match_question(previous)
    if mentioned_university and current_details and not guide:
        guide = admissions.BY_SLUG["apply"]
    guide_info = admissions.public(guide, url_for("main.guide_detail", slug=guide["slug"])) if guide else None
    guide_sources = [
        {"title": title, "url": link, "publisher": "eGov" if kind == "egov" else "ҰТО",
         "type": "web", "snippet": title}
        for title, link, kind in (guide["links"] if guide else [])
    ]


    # Conversational messages should never be sent to an encyclopaedia.
    smalltalk = conversation.smalltalk_reply(question) if mode in ("auto", "local", "ai") else None
    if smalltalk:
        answer = smalltalk
        source = "chat"
        provider = "TALAP AI"
    elif grant_alternative and mode in ("auto", "local"):
        answer = grant_alternative
        source = "guide"
        provider = "TALAP AI"
        guide_info = None
        title, link, _ = admissions.BY_SLUG["apply"]["links"][0]
        sources = [{"title": title, "url": link, "publisher": "eGov", "type": "web", "snippet": ""}]
    elif detail:
        previous_matches = service.search(conn, previous) if previous else []
        if previous_matches and previous_matches[0]["score"] >= chat_knowledge.CONFIDENT_SCORE:
            previous_match = previous_matches[0]
            related = chat_knowledge.related(conn, previous_match, chat_history)
            if related:
                related_match = related[0]
                answer = f'{related_match["question"]}\n\n{related_match["answer"]}'
                follow_ups = [row["question"] for row in related[1:]]
                source = "faq"
                provider = "Білім базасы"
        if not answer and guide:
            answer = chat_knowledge.guide_detail(guide, topic)
            source = "guide"
            provider = "TALAP AI · Нұсқаулық"
            sources = guide_sources
        if not answer:
            answer = ("Какую часть разобрать подробнее? Напишите тему и, если важно, вуз или программу."
                      if admissions.is_russian(question) or admissions.is_russian(topic)
                      else "Қай бөлігін нақтылайық? Тақырыпты, қажет болса ЖОО немесе оқу бағдарламасын жазыңыз.")
            provider = "TALAP AI"
    elif guide and current_details:
        answer = admissions.current_guidance(guide, question, mentioned_university)
        source = "guide"
        provider = "TALAP AI · Нұсқаулық"
        sources = guide_sources
        if mentioned_university:
            sources = [
                {"title": "Ресми қабылдау ақпараты", "url": mentioned_university["admission"],
                 "publisher": mentioned_university["short"], "type": "web", "snippet": ""},
                *guide_sources,
            ]
    elif mode == "auto" and not mentioned_university and not guide and chat_knowledge.needs_admission_context(question):
        answer = ("Уточните вуз, программу и год поступления. Например: «Какой порог ЕНТ на IT в AITU в 2027 году?»"
                  if admissions.is_russian(question) else
                  "ЖОО, бағдарлама және қабылдау жылын көрсетіңіз. Мысалы: «2027 жылы AITU-да IT бағытына түсуге қанша балл керек?»")
        provider = "TALAP AI"
    elif mentioned_university and guide:
        answer = admissions.university_guidance(guide, mentioned_university, question)
        source = "guide"
        provider = "TALAP AI · Нұсқаулық"
        sources = [
            {"title": "Ресми қабылдау ақпараты", "url": mentioned_university["admission"],
             "publisher": mentioned_university["short"], "type": "web", "snippet": ""},
            {"title": "Университет картасы", "url": url_for("main.university_detail", slug=mentioned_university["slug"]),
             "publisher": "TALAP AI", "type": "university", "snippet": ""},
        ]
    elif mode == "auto" and mentioned_university:
        answer = universities.quick_answer(mentioned_university)
        source = "university"
        provider = "TALAP · университет деректері"
        sources = [{"title": "Ресми университет сайты", "url": mentioned_university["site"],
                    "publisher": mentioned_university["short"], "type": "web", "snippet": ""},
                   {"title": "Университет картасы", "url": url_for("main.university_detail", slug=mentioned_university["slug"]),
                    "publisher": "TALAP AI", "type": "university", "snippet": ""}]
    elif mode == "auto" and guide and not strong_matches:
        answer = admissions.summary(guide, question)
        source = "guide"
        provider = "TALAP AI · ресми нұсқаулық"
        sources = guide_sources
    elif mode == "local" or (mode == "auto" and strong_matches):
        if best:
            answer = best["answer"]
            source = "faq"
            provider = "Білім базасы"
            follow_ups = [row["question"] for row in chat_knowledge.related(conn, best, chat_history)]
    elif mode == "ai" or (mode == "auto" and ai_key):
        if not ai_key:
            return jsonify({"error": "Meta AI іске қосылмаған. Жоба қалтасындағы .env файлына META_API_KEY енгізіңіз."}), 503
        try:
            answer = meta_api.answer(ai_key, current_app.config["META_MODEL"], question, strong_matches, chat_history)
            source = "ai"
            provider = "Meta AI · " + current_app.config["META_MODEL"]
        except meta_api.MetaAPIError as exc:
            if mode == "ai":
                return jsonify({"error": exc.user_message}), 502
            # Auto mode remains useful if the API is unreachable or rate-limited.
            current_app.logger.warning("Meta AI failed in auto mode: %s", exc)
    if not answer and mode in ("auto", "web") and source == "none":
        external = external_search.search_sources(question, web_key)
        status = external["status"]
        provider = external["provider"]
        sources = external["sources"]
        if sources:
            source = "web" if sources[0]["type"] == "web" else "wikipedia"
            answer = sources[0]["snippet"]
    if source == "none" and not answer:
        if admissions.is_russian(question):
            answer = ("Пока нет точного ответа. Напишите, о каком вузе или стране, программе и годе поступления идёт речь."
                      if status != "unavailable" else
                      "Внешний поиск сейчас недоступен. Уточните вуз, страну или тему, и я проверю базу знаний.")
        elif status == "unavailable":
            answer = "Интернет дереккөзі уақытша қолжетімсіз. Интернет байланысын тексеріңіз немесе «Білім базасы» режимін пайдаланыңыз."
        else:
            answer = "Бұл сұраққа сенімді жауап табылмады. Басқаша тұжырымдап көріңіз немесе ресми қабылдау комиссиясына хабарласыңыз."
    # Keep chat analytics consistent with external answers without re-running searches.
    if log_id := local.get("log_id"):
        if related_match:
            conn.execute("UPDATE query_log SET matched_faq_id=? WHERE id=?", (related_match["id"], log_id))
        conn.execute("UPDATE query_log SET answered=?, source=? WHERE id=?", (int(source != "none"), source, log_id))
        conn.commit()
    note = ""
    if source == "ai":
        note = ("Ответ сгенерирован Muse. Важные факты проверьте по первоисточнику."
                if admissions.is_russian(question)
                else "Жауапты Muse құрастырды. Маңызды деректерді бастапқы дереккөзден тексеріңіз.")
    elif source in ("web", "wikipedia"):
        note = "Интернет мәліметі — дереккөз үзіндісі, ресми ақпаратты тексеріңіз."
    response = jsonify({"question": question, "answer": answer, "source": source,
                        "provider": provider, "sources": sources, "status": status,
                        "note": note, "follow_ups": follow_ups,
                        "guide": guide_info})
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.post("/api/feedback")
def api_feedback():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Қате деректер."}), 400
    try:
        vote = data.get("rating")
        if type(vote) is not int:
            raise service.ValidationError("Бағалау сан түрінде болуы керек.")
        service.rate_chat_response(get_db(), data.get("question", ""), data.get("source", "none"), vote)
    except service.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    result = jsonify({"saved": True})
    result.headers["Cache-Control"] = "no-store"
    return result


@bp.post("/chat/clear")
def chat_clear():
    session.pop("chat", None)
    return redirect(url_for("main.chat"))


@bp.get("/api/suggest")
def api_suggest():
    text = request.args.get("q", "")[: service.MAX_SUGGEST_LEN]
    response = jsonify({"suggestions": service.suggest(get_db(), text)})
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.get("/faq/<int:faq_id>")
def faq_detail(faq_id: int):
    conn = get_db()
    try:
        item = service.get_faq(conn, faq_id)
    except service.NotFoundError:
        abort(404)
    return render_template(
        "faq_detail.html", item=item, related=service.related_faq(conn, faq_id), q=""
    )


@bp.get("/categories")
def categories():
    return render_template("categories.html", categories=service.list_categories(get_db()))


@bp.get("/categories/<int:category_id>")
def category(category_id: int):
    conn = get_db()
    try:
        cat = service.get_category(conn, category_id)
    except service.NotFoundError:
        abort(404)
    items = service.list_faq(conn, category_id=category_id)
    return render_template(
        "category.html", category=cat, items=items,
        categories=service.list_categories(conn),
    )


# ------------------------------------------------------------- әкімші

def _login_attempts() -> dict:
    return current_app.config.setdefault("LOGIN_ATTEMPTS", {})


def _is_blocked(ip: str) -> bool:
    now = time.monotonic()
    attempts = [t for t in _login_attempts().get(ip, []) if now - t < LOGIN_WINDOW_SECONDS]
    _login_attempts()[ip] = attempts
    return len(attempts) >= LOGIN_MAX_ATTEMPTS


@bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    error = None
    if request.method == "POST":
        ip = request.remote_addr or "?"
        if _is_blocked(ip):
            return render_template("error.html", code=429, message="Тым көп сәтсіз әрекет. Бірнеше минуттан соң қайталаңыз."), 429
        admin = service.authenticate(
            get_db(), request.form.get("username", ""), request.form.get("password", "")
        )
        if admin:
            _login_attempts().pop(ip, None)
            session.clear()
            session["admin_id"] = admin["id"]
            return redirect(url_for("main.admin_home"))
        _login_attempts().setdefault(ip, []).append(time.monotonic())
        error = "Логин немесе құпия сөз дұрыс емес."
    return render_template("admin_login.html", error=error)


@bp.post("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("main.index"))


@bp.get("/admin")
@login_required
def admin_home():
    conn = get_db()
    default_pw = service.verify_password(conn, session["admin_id"], DEFAULT_ADMIN[1])
    return render_template(
        "admin_dashboard.html", d=service.dashboard(conn), default_pw=default_pw, feedback=service.feedback_stats(conn)
    )


@bp.route("/admin/password", methods=["GET", "POST"])
@login_required
def admin_password():
    """Әкімші құпия сөзін ауыстыру."""
    if request.method == "POST":
        try:
            service.change_password(
                get_db(), session["admin_id"],
                request.form.get("old", ""), request.form.get("new", ""),
                request.form.get("repeat", ""),
            )
            flash("Құпия сөз өзгертілді.", "ok")
            return redirect(url_for("main.admin_home"))
        except service.ValidationError as exc:
            flash(str(exc), "error")
    return render_template("admin_password.html")


@bp.get("/admin/faq")
@login_required
def admin_faq():
    category_id = request.args.get("category", type=int)
    text = request.args.get("q", "")
    items = service.list_faq(get_db(), category_id=category_id, text=text)
    return render_template(
        "admin_faq.html", items=items, categories=service.list_categories(get_db()),
        selected=category_id, q=text,
    )


@bp.post("/admin/faq/import")
@login_required
def admin_faq_import():
    """CSV файлынан FAQ импорттау."""
    uploaded = request.files.get("file")
    if uploaded is None or not uploaded.filename:
        flash("CSV файлын таңдаңыз.", "error")
        return redirect(url_for("main.admin_faq"))
    try:
        report = importer.import_faq_csv(get_db(), uploaded.read())
        flash(f"CSV импортталды: {report.imported} FAQ жазбасы қосылды.", "ok")
    except service.ValidationError as exc:
        flash(f"CSV импортталмады: {exc}", "error")
    return redirect(url_for("main.admin_faq"))


def _faq_form(faq_id: int | None = None):
    conn = get_db()
    form = {
        "category_id": request.args.get("category", type=int) or "",
        "question": request.args.get("question", "")[: service.MAX_QUERY_LEN],
        "answer": "",
        "keywords": "",
    }
    if faq_id is not None:
        try:
            form = service.get_faq(conn, faq_id)
        except service.NotFoundError:
            abort(404)
    if request.method == "POST":
        form = {
            "category_id": request.form.get("category_id", type=int),
            "question": request.form.get("question", ""),
            "answer": request.form.get("answer", ""),
            "keywords": request.form.get("keywords", ""),
        }
        try:
            if faq_id is None:
                service.create_faq(conn, **form)
                flash("Жазба қосылды.", "ok")
            else:
                service.update_faq(conn, faq_id, **form)
                flash("Жазба сақталды.", "ok")
            return redirect(url_for("main.admin_faq"))
        except service.ValidationError as exc:
            flash(str(exc), "error")
    return render_template(
        "admin_faq_form.html", form=form, faq_id=faq_id,
        categories=service.list_categories(conn),
    )


@bp.route("/admin/faq/new", methods=["GET", "POST"])
@login_required
def admin_faq_new():
    return _faq_form()


@bp.route("/admin/faq/<int:faq_id>/edit", methods=["GET", "POST"])
@login_required
def admin_faq_edit(faq_id: int):
    return _faq_form(faq_id)


@bp.post("/admin/faq/<int:faq_id>/delete")
@login_required
def admin_faq_delete(faq_id: int):
    try:
        service.delete_faq(get_db(), faq_id)
        flash("Жазба жойылды.", "ok")
    except service.NotFoundError:
        abort(404)
    return redirect(url_for("main.admin_faq"))


@bp.post("/admin/categories/new")
@login_required
def admin_category_new():
    try:
        service.create_category(
            get_db(), request.form.get("name", ""), request.form.get("icon", "")
        )
        flash("Санат қосылды.", "ok")
    except service.ValidationError as exc:
        flash(str(exc), "error")
    return redirect(url_for("main.admin_faq"))


@bp.post("/admin/categories/<int:category_id>/delete")
@login_required
def admin_category_delete(category_id: int):
    try:
        service.delete_category(get_db(), category_id)
        flash("Санат жойылды.", "ok")
    except service.NotFoundError:
        abort(404)
    except service.ValidationError as exc:
        flash(str(exc), "error")
    return redirect(url_for("main.admin_faq"))


@bp.get("/admin/feedback")
@login_required
def admin_feedback():
    return render_template("admin_feedback.html", feedback=service.feedback_stats(get_db()))


@bp.get("/admin/log")
@login_required
def admin_log():
    date_from = request.args.get("from", "")
    date_to = request.args.get("to", "")
    only_unanswered = request.args.get("unanswered") == "1"
    entries, error = [], None
    try:
        entries = service.get_log(get_db(), date_from, date_to, only_unanswered)
    except service.ValidationError as exc:
        error = str(exc)
    return render_template(
        "admin_log.html", entries=entries, error=error, stats=service.log_stats(get_db()),
        date_from=date_from, date_to=date_to, only_unanswered=only_unanswered,
    )


@bp.get("/admin/log.csv")
@login_required
def admin_log_csv():
    """Журналды CSV (UTF-8 BOM, Excel-де ашылады) ретінде жүктеу."""
    try:
        entries = service.get_log(
            get_db(), request.args.get("from", ""), request.args.get("to", ""),
            request.args.get("unanswered") == "1", limit=service.MAX_LOG_LIMIT,
        )
    except service.ValidationError as exc:
        flash(str(exc), "error")
        return redirect(url_for("main.admin_log"))
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["created_at", "query", "answered", "matched_question", "score"])
    for e in entries:
        # формула енгізуден қорғау (Excel): =, +, -, @ бастапқы таңбалары
        query = e["query_text"]
        if query[:1] in ("=", "+", "-", "@"):
            query = "'" + query
        writer.writerow([e["created_at"], query, e["answered"], e["matched_question"] or "", e["score"]])
    data = "\ufeff" + buffer.getvalue()
    return Response(
        data, mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=query_log.csv"},
    )


@bp.get("/admin/backup")
@login_required
def admin_backup():
    return render_template(
        "admin_backup.html", backups=backup.list_backups(current_app.config["BACKUP_DIR"])
    )


@bp.post("/admin/backup/create")
@login_required
def admin_backup_create():
    try:
        path = backup.create_backup(current_app.config["DATABASE"], current_app.config["BACKUP_DIR"])
        flash(f"Көшірме жасалды: {path.name}", "ok")
    except backup.BackupError as exc:
        flash(str(exc), "error")
    return redirect(url_for("main.admin_backup"))


@bp.post("/admin/backup/restore")
@login_required
def admin_backup_restore():
    close_db()  # қалпына келтіру алдында ағымдағы қосылымды жабамыз
    try:
        info = backup.restore_backup(
            current_app.config["DATABASE"], current_app.config["BACKUP_DIR"],
            request.form.get("name", ""), require_admin=True,
        )
    except backup.BackupError as exc:
        flash(str(exc), "error")
        return redirect(url_for("main.admin_backup"))
    session.clear()
    flash(f"Қалпына келтірілді: {info['restored']} (қауіпсіздік көшірмесі: {info['safety_copy']})", "ok")
    return redirect(url_for("main.admin_login"))


@bp.get("/admin/backup/<name>/download")
@login_required
def admin_backup_download(name: str):
    """Download existing backup as a file (basename is strictly validated)."""
    try:
        source = backup.resolve_backup(current_app.config["BACKUP_DIR"], name)
    except backup.BackupError:
        abort(404)
    return send_file(source, as_attachment=True, download_name=source.name,
                     mimetype="application/vnd.sqlite3")


@bp.post("/admin/backup/upload")
@login_required
def admin_backup_upload():
    uploaded = request.files.get("file")
    if not uploaded or not uploaded.filename.lower().endswith((".sqlite", ".db")):
        flash(".sqlite немесе .db файлын таңдаңыз.", "error")
        return redirect(url_for("main.admin_backup"))
    try:
        path = backup.import_backup(current_app.config["BACKUP_DIR"], uploaded.read())
        flash(f"Файл жүктелді: {path.name}. Қалпына келтіру үшін «Қалпына келтіру» түймесін басыңыз.", "ok")
    except backup.BackupError as exc:
        flash(str(exc), "error")
    return redirect(url_for("main.admin_backup"))
