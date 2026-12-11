"""Curated, sourced university directory for an educational demo.

Facts are snapshots from official university websites (checked 2026-11-21).
No admission scores, tuition fees, first-person reviews or scholarship promises are invented.
"""
from __future__ import annotations

import re

UNIVERSITIES = [
    {
        "slug": "korkyt-ata", "name": "Қорқыт Ата университеті", "short": "Korkyt Ata", "city": "Қызылорда",
        "emoji": "✦", "accent": "emerald", "featured": True, "aliases": "Коркыт Кызылорда Кызылординский Университет Korkyt Qorqyt", "location": "Қызылорда, Әйтеке би көшесі, 29А",
        "tagline": "Сыр еліндегі білім мен жаңашылдықтың жүрегі",
        "description": "1937 жылдан бастау алатын білім беру дәстүрі, жаңа цифрлық бағыттар, ғылыми орталықтар және белсенді студенттік орта.",
        "areas": ["IT және жасанды интеллект", "Педагогика", "Инженерия", "Экономика және құқық", "Жаратылыстану ғылымдары", "Өнер және дизайн"],
        "site": "https://korkyt.edu.kz/", "admission": "https://korkyt.edu.kz/ru",
        "stats": [("≈11 500", "студент · 2026"), ("147", "білім беру бағдарламасы · 2026"), ("6", "институт"), ("3 411", "2026–27 жаңа білім алушы")],
        "campus_image": "https://korkyt.edu.kz/files/Matbaza/korpus/222.jpg",
        "gallery": [
            {"url": "https://korkyt.edu.kz/files/Matbaza/korpus/222.jpg", "alt": "Қорқыт Ата университетінің бас ғимараты", "label": "Бас ғимарат"},
            {"url": "https://korkyt.edu.kz/files/Matbaza/korpus/IMGL8243-1.JPG", "alt": "Университеттің оқу корпусы", "label": "Оқу корпусы"},
            {"url": "https://korkyt.edu.kz/files/Matbaza/Library/P1311094.JPG", "alt": "Университет ғылыми кітапханасы", "label": "Кітапхана"},
        ],
        "facilities": [
            ("📚", "Жаңа кітапхана", "Оқу мен ғылыми зерттеулерге арналған жаңартылған кітапхана кеңістігі."),
            ("🤖", "AI институты", "Бағдарламалау, киберқауіпсіздік, жасанды интеллект және деректер талдау бағыттары."),
            ("🧑‍🤝‍🧑", "Студенттік клубтар", "Мәдени іс-шаралар, спорт, жастар ұйымдары мен академиялық ұтқырлық."),
            ("🏠", "Жатақхана", "Университеттің ресми хабарламасында 6 жатақханада 1667 орын көрсетілген (2025–26)."),
        ],
        "pathway": [
            ("Мамандықты анықта", "Қызықтыратын бағытты таңдап, бейіндік пәндер мен білім беру бағдарламасын салыстыр."),
            ("Талаптарды тексер", "Қабылдау комиссиясының ресми ережелерін, ҰБТ және емтихан талаптарын нақтыла."),
            ("Құжат дайында", "eGov қызметтерін және университет жариялаған құжаттар тізімін тексер."),
            ("Өтінім жібер", "Өтінішті ресми арна арқылы жіберіп, қабылдау комиссиясымен мәртебесін раста."),
        ],
        "sources": [
            ("2026 жылғы студенттер мен бағдарламалар", "https://korkyt.edu.kz/en/article/2831"),
            ("2026–2027 қабылдау көрсеткіші", "https://korkyt.edu.kz/index.php/article/2727"),
            ("Жасанды интеллект институты", "https://korkyt.edu.kz/index.php/ru/departments/26"),
            ("Кітапхана туралы жаңалық", "https://korkyt.edu.kz/ru/article/2298"),
            ("Студенттік өмір және жатақхана", "https://korkyt.edu.kz/index.php/ru/article/2464"),
            ("Ресми фотогалерея", "https://korkyt.edu.kz/ru/matbase/2"),
        ],
        "reviews": {
            "score": "4.4 / 5", "count": "97", "source": "Google Maps · 21.11.2026",
            "summary": "Бұл — ашық анықтамалықтағы жиынтық баға. Пікірлерді толық оқу үшін карталардағы университет профилін ашып, жаңа жазбалардың күнін тексеріңіз.",
            "note": "Бұл — сыртқы платформадағы ашық бағаларға қысқаша шолу, университеттің ресми рейтингі емес. Нақты пікірлер уақыт өте өзгеруі мүмкін.",
        },
    },
    {"slug":"enu","name":"Л.Н. Гумилев атындағы ЕҰУ","short":"ENU","aliases":"ЕНУ Гумилев Gumilyov","city":"Астана","emoji":"🏛️","accent":"violet","tagline":"Елордадағы көпсалалы университет","description":"Ғылым, педагогика, IT, жаратылыстану және әлеуметтік-гуманитарлық бағыттарды зерттеуге арналған нұсқа.","areas":["IT","Ғылым","Педагогика","Әлеуметтік ғылымдар"],"site":"https://enu.enu.kz/","admission":"https://enu.enu.kz/ru/page/applicants/bachelor"},
    {"slug":"kaznu","name":"Әл-Фараби атындағы ҚазҰУ","short":"KazNU","aliases":"КазНУ Казахский национальный университет аль Фараби","city":"Алматы","emoji":"🌐","accent":"blue","tagline":"Ғылыми зерттеу мен кең таңдау","description":"Классикалық көпсалалы университет; бағдарламаларды ресми каталогтан тексеріңіз.","areas":["Ғылым","IT","Экономика","Гуманитарлық ғылымдар"],"site":"https://farabi.university/?lang=ru","admission":"https://farabi.university/?lang=ru"},
    {"slug":"nu","name":"Nazarbayev University","short":"NU","aliases":"Назарбаев университет НУ","city":"Астана","emoji":"🧬","accent":"coral","tagline":"Ағылшын тіліндегі зерттеу ортасы","description":"Халықаралық бағыттар мен бөлек қабылдау талаптары бар университет. Өтінім шарттарын ресми сайттан тексеріңіз.","areas":["Инженерия","Зерттеу","IT","Ғылым"],"site":"https://nu.edu.kz/","admission":"https://nu.edu.kz/admissions/how-to-apply/foundation-undergraduate/regular-admissions/"},
    {"slug":"aitu","name":"Astana IT University","short":"AITU","aliases":"АИТУ Астана Айти","city":"Астана","emoji":"💻","accent":"indigo","tagline":"IT, цифрлық технологиялар және AI","description":"IT бағыттарындағы бағдарламалар мен қабылдау жолдарына арналған ресми нұсқаулық бар.","areas":["IT","Жасанды интеллект","Киберқауіпсіздік","Бизнес"],"site":"https://astanait.edu.kz/ru","admission":"https://astanait.edu.kz/ru/how-to-apply"},
    {"slug":"sdu","name":"SDU University","short":"SDU","aliases":"СДУ Сулейман Демирель","city":"Қаскелең","emoji":"📐","accent":"rose","tagline":"IT, бизнес, педагогика және студенттік өмір","description":"Кампус өмірі, студенттік ұйымдар және қабылдау жолдары жайлы мәліметті ресми сайттан қараңыз.","areas":["IT","Бизнес","Педагогика"],"site":"https://sdu.edu.kz/","admission":"https://sdu.edu.kz/ru/admission/"},
    {"slug":"satbayev","name":"Satbayev University","short":"Satbayev","aliases":"Сатпаев Сатбаев","city":"Алматы","emoji":"⚙️","accent":"orange","tagline":"Инженерлік және техникалық бағыттар","description":"Ғылым, технология және инженерияға басымдық беретін жоғары оқу орны.","areas":["Инженерия","IT","Энергетика","Геология"],"site":"https://satbayev.university/ru","admission":"https://satbayev.university/ru/entrant-guide"},
    {"slug":"auezov","name":"М. Әуезов атындағы университет","short":"Auezov","aliases":"Ауэзов Южно Казахстанский университет","city":"Шымкент","emoji":"🌿","accent":"mint","tagline":"Оңтүстіктегі көпсалалы білім ортасы","description":"Инженерлік, әлеуметтік және гуманитарлық білім бағыттарын ұсынатын университет.","areas":["Инженерия","Педагогика","Бизнес","Гуманитарлық ғылымдар"],"site":"https://auezov.edu.kz/rus","admission":"https://priem.auezov.edu.kz/ru/"},
]
BY_SLUG = {u["slug"]: u for u in UNIVERSITIES}

# Official pages describing student housing. Availability is set by each university.
HOUSING_SOURCES = {
    "korkyt-ata": "https://korkyt.edu.kz/index.php/ru/article/2464",
    "enu": "https://enu.kz/ru/news/5264",
    "kaznu": "https://farabi.university/students/kampus/47?active_tab_order=5&page=2",
    "nu": "https://nu.edu.kz/visitors/dormitories/",
    "aitu": "https://astanait.edu.kz/en/students-dormitory",
    "sdu": "https://sdu.edu.kz/en/accomodation/",
    "satbayev": "https://dormitory.satbayev.university/",
    "auezov": "https://auezov.edu.kz/students.html",
}


# Navigation logo assets: official-site icons (Google favicon proxy) or Commons files.
UNIVERSITY_LOGOS = {'korkyt-ata': 'https://www.google.com/s2/favicons?domain=korkyt.edu.kz&sz=128', 'enu': 'https://www.google.com/s2/favicons?domain=enu.kz&sz=128', 'kaznu': 'https://www.google.com/s2/favicons?domain=farabi.university&sz=128', 'nu': 'https://www.google.com/s2/favicons?domain=nu.edu.kz&sz=128', 'aitu': 'https://commons.wikimedia.org/wiki/Special:FilePath/Logo_astana_it_university.png', 'sdu': 'https://commons.wikimedia.org/wiki/Special:FilePath/SDU.new.logo.small.png', 'satbayev': 'https://commons.wikimedia.org/wiki/Special:FilePath/Satbayev_University.jpg', 'auezov': 'https://commons.wikimedia.org/wiki/Special:FilePath/Auezov_South_Kazakhstan_University_logo.png'}
for _campus in UNIVERSITIES:
    _campus["logo_url"] = UNIVERSITY_LOGOS.get(_campus["slug"], "")
    _campus["housing"] = HOUSING_SOURCES.get(_campus["slug"], "")

QUESTION_ALIASES = {
    "korkyt-ata": ("коркыт", "қорқыт", "korkyt", "кызылординск", "қызылорда университет"),
    "enu": ("гумилев", "гумилёв", "гумилев атындағы", "еұу", "ену", "enu "),
    "kaznu": ("казну", "қазұу", "әл-фараби", "аль-фараби", "kaznu"),
    "nu": ("назарбаев университет", "nazarbayev university"),
    "aitu": ("astana it", "aitu", "астана ит"),
    "sdu": ("sdu", "сду", "сулейман демирель"),
    "satbayev": ("сатпаев университет", "сатбаев университет", "satbayev"),
    "auezov": ("аузов", "ауэзов", "әуезов", "auezov"),
}


def match_question(question: str) -> dict | None:
    """Detect an explicit university mention; don't steal generic conversation."""
    text = question.casefold()
    for slug, words in QUESTION_ALIASES.items():
        if any(re.search(r"(?<!\w)" + re.escape(word.strip()) + (
            r"(?!\w)" if len(word.strip()) <= 5 else ""
        ), text) for word in words):
            return BY_SLUG[slug]
    return None


def quick_answer(university: dict) -> str:
    facts = university.get("stats", [])
    stats = "; ".join(f"{a} — {b}" for a, b in facts[:2])
    return (f"🎓 {university['name']} ({university['city']}).\n"
            f"{university['description']}\n"
            f"Бағыттар: {', '.join(university['areas'])}.\n"
            + (f"2026 деректері: {stats}.\n" if stats else "")
            + "Толық ақпарат пен қабылдау талаптарын университеттің ресми сайтынан тексеріңіз.")
