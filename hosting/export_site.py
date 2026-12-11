"""Build the ChatGPT Sites snapshot from public teaching data and Flask views."""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from contextlib import closing
from dataclasses import asdict
from itertools import combinations
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "hosting" / "sites"
STATIC_DIR = ROOT / "app" / "static"
sys.path.insert(0, str(ROOT))
sys.path.append(str(ROOT / "vendor"))

from app import admissions, chat_knowledge, conversation, create_app, db, grant_quiz, meta_api, service, universities


ASSET_VERSIONS = {p.relative_to(STATIC_DIR).as_posix(): sha256(p.read_bytes()).hexdigest()[:12]
                  for p in STATIC_DIR.rglob("*") if p.is_file()}


def prepare_html(html: str) -> str:
    html = re.sub(r'<meta name="csrf-token" content="[^"]+">',
                  '<meta name="csrf-token" content="sites-faq">', html)
    html = re.sub(r'(name="csrf_token" value=")[^"]+', r'\g<1>sites-faq', html)
    html = re.sub(r'<a href="/admin/login" class="nav-admin">.*?</a>', '', html)
    html = html.replace('FAQ + Wikipedia · Meta AI қосылмаған', '<!-- TALAP_CHAT_PROVIDER -->')
    html = re.sub(r'<label><input type="radio" name="chat-mode" value="web">.*?</label>', '', html)
    html = html.replace('<span data-ui="knowledge">▣ Білім базасы</span></label>',
                        '<span data-ui="knowledge">▣ Білім базасы</span></label><!-- TALAP_META_OPTION -->')
    html = re.sub(r'"/static/([\w./-]+)"',
                  lambda match: f'"/static/{match[1]}?v={ASSET_VERSIONS[match[1]]}"', html)
    return html.replace('Интернет дереккөздері', 'Білім базасы')


def export() -> None:
    for key in ("META_API_KEY", "BRAVE_API_KEY", "ADMIN_USERNAME", "ADMIN_PASSWORD"):
        os.environ[key] = ""
    with TemporaryDirectory(prefix="talap-site-export-") as temp:
        folder = Path(temp)
        app = create_app({"TESTING": True, "DATABASE": str(folder / "faq.sqlite"),
                          "BACKUP_DIR": str(folder / "backups"), "META_API_KEY": "", "BRAVE_API_KEY": ""})
        with closing(db.connect(app.config["DATABASE"])) as conn:
            db.load_seed(conn, app.config["SEED_FILE"])
            categories = service.list_categories(conn)
            faq = [dict(row) for row in conn.execute(
                "SELECT f.id AS faq_id, f.question, f.answer, f.keywords, c.name AS category, c.icon "
                "FROM faq f JOIN categories c ON c.id = f.category_id ORDER BY f.id"
            )]
            popular = service.popular_faq(conn)

        pages = {}
        with app.test_client() as client:
            def capture(path: str, expected: int = 200) -> str:
                response = client.get(path)
                if response.status_code != expected:
                    raise RuntimeError(f"{path}: expected {expected}, got {response.status_code}")
                return prepare_html(response.get_data(as_text=True))

            routes = ["/", "/chat", "/planner", "/play", "/guides", "/universities", "/categories",
                      "/careers", "/admission", "/admission/grant-quiz", "/guides/study-abroad", "/guides/study-abroad?lang=ru"]
            routes += [f"/guides/{guide['slug']}" for guide in admissions.GUIDES]
            routes += [f"/universities/{school['slug']}" for school in universities.UNIVERSITIES]
            routes += [f"/categories/{category['id']}" for category in categories]
            routes += [f"/faq/{entry['faq_id']}" for entry in faq]
            for path in routes:
                pages[path] = capture(path)

            search = capture("/search")
            search = re.sub(r"(</section>).*?(</main>)", r"\1<!-- TALAP_RESULTS -->\2", search, count=1, flags=re.S)
            pages["/search"] = search.replace('value=""', 'value="TALAP_SEARCH_QUERY"', 1)
            pages["/chat"] = re.sub(r'(<div id="chat-messages"[^>]*>)', r'\1<!-- TALAP_DIRECT_CHAT -->',
                                    pages["/chat"], count=1)
            pages["404"] = capture("/universities/not-a-university", 404)

            compare = "/universities/compare"
            pages[compare] = capture(compare)
            pages["compare_error"] = capture(f"{compare}?university=invalid", 400)
            slugs = sorted(school["slug"] for school in universities.UNIVERSITIES)
            for slug in slugs:
                route = f"{compare}?pick={slug}"
                pages[route] = capture(route)
            for size in (2, 3):
                for selected in combinations(slugs, size):
                    route = f"{compare}?{urlencode({'university': selected}, doseq=True)}"
                    pages[route] = capture(route)

    guides = {
        guide["slug"]: {
            "card": admissions.public(guide, f"/guides/{guide['slug']}"),
            "answer": admissions.summary(guide),
            "russian_title": guide["title_ru"],
            "russian_steps": admissions.RUSSIAN_STEPS[guide["slug"]],
        }
        for guide in admissions.GUIDES
    }
    schools = [{"slug": school["slug"], "name": school["name"], "short": school["short"],
                "site": school["site"], "admission": school["admission"],
                "aliases": universities.QUESTION_ALIASES[school["slug"]],
                "answer": universities.quick_answer(school)} for school in universities.UNIVERSITIES]
    smalltalk = {phrase: conversation.smalltalk_reply(phrase) for phrase in sorted(
        conversation.GREETINGS | conversation.THANKS | conversation.BYE | conversation.HOW | {"расскажи анекдот", "әзіл айт"}
    )}
    data = {"pages": pages, "faq": faq, "popular": popular, "guides": guides,
            "schools": schools, "smalltalk": smalltalk, "guide_terms": admissions.INTENT_TERMS,
            "stopwords": sorted(service.STOPWORDS), "min_score": service.MIN_SCORE,
            "stem_length": service.STEM_LEN, "max_question": service.MAX_QUERY_LEN,
            "elaboration": sorted(chat_knowledge._ELABORATION),
            "grant_alternatives": chat_knowledge.GRANT_ALTERNATIVES,
            "grant_quiz": [asdict(question) for question in grant_quiz.QUESTIONS],
            "meta": {"model": meta_api.DEFAULT_MODEL, "instructions": meta_api.INSTRUCTIONS,
                     "errors": meta_api.STATUS_MESSAGES}}
    (SITE / "snapshot.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    shutil.copytree(STATIC_DIR, SITE / "assets", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns(".*", "__pycache__"))
    print(f"Exported {len(pages)} views, {len(faq)} FAQ entries and {len(schools)} universities")


if __name__ == "__main__":
    export()
