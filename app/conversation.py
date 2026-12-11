"""Small-talk and safe chat context for the admissions assistant.

Kept separate from Flask so routing rules are easy to test.
"""
from __future__ import annotations

import re


GREETINGS = {
    "привет", "приветик", "здравствуй", "здравствуйте", "доброе утро",
    "добрый день", "добрый вечер", "салам", "салем", "сәлем",
    "сәлеметсіз бе", "сәлеметсіздер ме", "қайырлы таң", "қайырлы күн",
    "қайырлы кеш", "hello", "hi", "hey", "ассалаумағалейкум",
    "ассаламу алейкум", "привет как дела", "сәлем қалайсың",
}
THANKS = {"спасибо", "спасибочки", "благодарю", "рахмет", "рақмет", "көп рақмет", "thanks", "thank you"}
BYE = {"пока", "до свидания", "сау бол", "сау болыңыз", "bye", "goodbye"}
ABOUT = {"кто ты", "как тебя зовут", "что ты умеешь", "чем можешь помочь",
         "сен кімсің", "атың кім", "не істей аласың", "what can you do", "who are you"}
HOW = {"как дела", "как ты", "как поживаешь", "қалайсың", "қал қалай", "how are you"}


def smalltalk_reply(question: str) -> str | None:
    """Only match entire short conversational utterances, not questions about words."""
    cleaned = " ".join(re.sub(r"[^\w\s]", " ", question.lower()).split())
    if not cleaned or len(cleaned) > 48:
        return None
    language = "kk" if re.search(r"[әғқңөұүһі]", cleaned) or cleaned in {"салем", "рахмет", "ассалаумағалейкум"} else (
        "en" if re.search(r"[a-z]", cleaned) and not re.search(r"[а-яё]", cleaned) else "ru"
    )
    replies = {
        "greet": {
            "kk": "Сәлем! 👋 Мен TALAP AI — білім, университет, ғылым, IT, тілдер және күнделікті қызық сұрақтар жайлы сөйлесетін цифрлық досыңмын. Не туралы білгің келеді? 😄",
            "ru": "Привет! 👋 Я TALAP AI — твой цифровой помощник для учёбы и любопытных вопросов. Обсудим университеты, IT, языки, науку, карьеру или даже просто поболтаем! 😄",
            "en": "Hi! 👋 I'm TALAP AI, your digital study buddy. Ask me about universities, AI, languages, science, careers, or anything you're curious about! 😄",
        },
        "thanks": {
            "kk": "Әрқашан қуана көмектесемін! 😊 Жаңа сұрағыңыз болса, жазыңыз.",
            "ru": "Пожалуйста! 😊 Пиши, когда появится новый вопрос!",
            "en": "You're welcome! 😊 I'm here for your next question.",
        },
        "bye": {"kk": "Сау болыңыз! Жаңа білім әлемінде сәттілік! 👋", "ru": "Пока! 👋 Удачи в учёбе и новых открытиях!", "en": "Goodbye! 👋 Have fun learning something new!"},
        "about": {
            "kk": "Мен TALAP AI, білім әлеміндегі цифрлық көмекшімін. FAQ базасынан жауап табамын, Meta AI кілті қосылса еркін сөйлесе аламын, ал сыртқы іздеу үшін дереккөздерді көрсетемін.",
            "ru": "Я TALAP AI — чатбот для учёбы, университетов и любых любопытных вопросов. Ищу ответы в базе знаний, могу общаться через Meta AI (если подключён ключ) и показываю источники при внешнем поиске.",
            "en": "I'm TALAP AI, a friendly digital learning assistant. I search the FAQ, can chat with Meta AI when configured, and show sources for external search.",
        },
        "how": {"kk": "Жақсы, рақмет! 😊 Бүгін не жайлы сөйлесеміз?", "ru": "Всё отлично, спасибо! 😊 О чём поговорим сегодня?", "en": "Doing great, thanks! 😊 What would you like to explore today?"},
    }
    # Answer common identity / humor messages even if a provider is offline.
    if cleaned in {"сколько тебе лет", "сколько лет", "жасың нешеде", "how old are you"}:
        return {"kk": "Менің жасым жоқ — мен цифрлық көмекшімін! 🤖 Бірақ білім алуға деген құштарлығым мәңгі жас. 😄",
                "ru": "Мне не нужны свечки на торте — я цифровой помощник! 🤖 Но любопытства у меня на все 100 лет. 😄",
                "en": "I don't have a human age — I'm a digital study buddy! 🤖 Forever curious. 😄"}[language]
    if cleaned in {"расскажи анекдот", "пошути", "шутка", "әзіл айт", "айтып бер әзіл", "tell me a joke"}:
        return {"kk": "Ұстаз: «Неге тапсырманы AI-ға бердің?» Студент: «Топтық жұмыс қой: мен сұрадым, ол ойланды!» 😄",
                "ru": "Преподаватель: «Почему домашку делал ИИ?» Студент: «Так это же групповая работа: я задавал вопросы!» 😄",
                "en": "Teacher: 'Did AI write your homework?' Student: 'No, we collaborated — I asked the questions!' 😄"}[language]
    if cleaned in {"что любишь", "ты умеешь шутить", "сен әзілдей аласың ба"}:
        return {"kk": "Мен сұрақтарды, жаңа идеяларды және қызық әзілдерді жақсы көремін! ✨",
                "ru": "Обожаю любопытные вопросы, интересные идеи и хорошие шутки. ✨",
                "en": "I love curious questions, great ideas and clever jokes! ✨"}[language]
    for kind, phrases in (("greet", GREETINGS), ("thanks", THANKS), ("bye", BYE), ("about", ABOUT), ("how", HOW)):
        if cleaned in phrases:
            return replies[kind][language]
    return None


def clean_history(value: object) -> list[dict[str, str]]:
    """Bound untrusted client history before sending a provider request."""
    if not isinstance(value, list):
        return []
    cleaned: list[dict[str, str]] = []
    for item in value[-8:]:
        if not isinstance(item, dict) or item.get("role") not in ("user", "bot"):
            continue
        body = item.get("text")
        if isinstance(body, str) and body.strip():
            cleaned.append({"role": item["role"], "text": body.strip()[:700]})
    return cleaned
