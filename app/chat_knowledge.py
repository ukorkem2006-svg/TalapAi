"""Conversation over the editable local admissions knowledge base."""

from app import admissions, conversation, service

CONFIDENT_SCORE = 0.70
_ELABORATION = {
    "подробнее", "расскажи подробнее", "расскажите подробнее", "можно подробнее",
    "поясни", "объясни подробнее", "что дальше", "какой следующий шаг",
    "толығырақ", "толығырақ айт", "толығырақ айта аласыз ба", "нақтырақ айт",
    "сосын не істеймін", "келесі қадам қандай", "tell me more", "what next",
}

GRANT_ALTERNATIVES = {
    "грант ала алмасам не істеймін": (
        "Алдымен таңдаған ЖОО-дан ақылы бөлімге қабылдау шарттарын және өтініш мерзімін біліңіз. "
        "Оқу ақысын, төлем кестесін және ЖОО-ның ішкі шәкіртақысы не жеңілдігі бар-жоғын сұраңыз. "
        "Басқа бағдарлама немесе оқу орнын да салыстырыңыз. Қай ЖОО мен мамандықты қарастырып жүрсіз?"
    ),
    "что делать если не получил грант": (
        "Сначала уточните в выбранном вузе условия и сроки платного поступления. "
        "Спросите о стоимости, графике оплаты, внутренних стипендиях и скидках. "
        "Сравните условия с другой программой или вузом. В какой вуз и на какую программу вы собирались?"
    ),
    "what can i do if i did not receive a grant": (
        "Ask your university about application requirements and deadlines for fee-paying admission. "
        "Check tuition, payment schedules and any institutional scholarships or discounts. "
        "Compare another university or programme. Which university and programme were you considering?"
    ),
}


def wants_detail(question: str) -> bool:
    return " ".join(service.tokenize(question)) in _ELABORATION


def last_topic(history: list[dict]) -> str:
    return next((turn["text"] for turn in reversed(history) if turn["role"] == "user"
                 and not wants_detail(turn["text"]) and not conversation.smalltalk_reply(turn["text"])), "")


def related(conn, match: dict, history: list[dict], limit: int = 3) -> list[dict]:
    origin = service.get_faq(conn, match["faq_id"])
    asked = {tuple(service.tokenize(turn["text"])) for turn in history if turn["role"] == "user"}
    previous_answers = [turn["text"] for turn in history if turn["role"] == "bot"]
    topic = set(service.significant_stems(origin["question"] + " " + origin["keywords"]))
    candidates = []
    for row in service.list_faq(conn, category_id=origin["category_id"]):
        if row["id"] == origin["id"] or row["answer"] == origin["answer"]:
            continue
        if tuple(service.tokenize(row["question"])) in asked or any(row["answer"] in text for text in previous_answers):
            continue
        stems = set(service.significant_stems(row["question"] + " " + row["keywords"]))
        candidates.append((admissions.is_russian(row["question"]) == admissions.is_russian(origin["question"]),
                           len(topic & stems), row))
    candidates.sort(key=lambda match: (not match[0], -match[1], match[2]["id"]))
    return [row for _, _, row in candidates[:limit]]


def guide_detail(guide: dict, topic: str) -> str:
    if admissions.is_russian(topic):
        return f'{guide["title_ru"]}\n\n{admissions.RUSSIAN_STEPS[guide["slug"]]}'
    steps = "\n".join(f"{index}. {title}: {text}" for index, (title, text) in enumerate(guide["steps"], 1))
    details = f'{guide["title"]}\n\n{steps}'
    if guide["documents"]:
        details += "\n\nДайындық тізімі:\n• " + "\n• ".join(guide["documents"])
    return details


def needs_admission_context(question: str) -> bool:
    if not admissions.current_details(question):
        return False
    stems = set(service.significant_stems(question))
    return bool(stems & {"балл", "балло", "обуче", "оқу", "посту", "қабыл", "конку"})
