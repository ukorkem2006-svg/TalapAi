"""External-source search with explicit attribution.

Works without credentials via Wikipedia, and can search the wider web with an
optional Brave Search API key. Does not manufacture summaries or crawl URLs.
"""
from __future__ import annotations

import html
import json
import re
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

TIMEOUT = 5
MAX_SOURCES = 3
USER_AGENT = "TalapAIStudentProject/3.0 (educational Python web app)"
_cache: dict[tuple[str, str, str], tuple[float, list[dict]]] = {}
_cache_lock = threading.Lock()
CACHE_SECONDS = 600


class ExternalSearchError(Exception):
    """Network/API error that is safe to display to users."""


def _language(question: str) -> str:
    """Detect rough user language for Wikipedia; never implies NLP certainty."""
    words = question.lower()
    if re.search(r"[әғқңөұүһі]", words):
        return "kk"
    if re.search(r"[а-яё]", words):
        return "ru"
    return "en"


def _request_json(url: str, headers: dict[str, str] | None = None) -> dict:
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json", **(headers or {})})
    try:
        with urlopen(req, timeout=TIMEOUT) as resp:
            if resp.status != 200:
                raise ExternalSearchError("Сыртқы дереккөз уақытша қолжетімсіз.")
            payload = resp.read(350_000)
        result = json.loads(payload)
        return result if isinstance(result, dict) else {}
    except (URLError, HTTPError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
        raise ExternalSearchError("Интернет дереккөзінен жауап алу мүмкін болмады. Кейінірек қайталап көріңіз.") from exc


def _clip(text: str, max_len: int = 430) -> str:
    plain = html.unescape(re.sub(r"<[^>]+>", "", text or ""))
    plain = re.sub(r"\s+", " ", plain).strip()
    return plain[:max_len].rsplit(" ", 1)[0] + "…" if len(plain) > max_len else plain


def wikipedia_search(question: str, lang: str | None = None) -> list[dict]:
    lang = lang if lang in ("kk", "ru", "en") else _language(question)
    params = urlencode({"action": "query", "list": "search", "srsearch": question, "srlimit": MAX_SOURCES,
                        "srprop": "snippet", "format": "json", "formatversion": "2"})
    data = _request_json(f"https://{lang}.wikipedia.org/w/api.php?{params}")
    found = []
    for item in data.get("query", {}).get("search", [])[:MAX_SOURCES]:
        title = str(item.get("title", ""))[:150]
        snippet = _clip(str(item.get("snippet", "")))
        if not title or not snippet:
            continue
        found.append({"title": title, "snippet": snippet,
                      "url": f"https://{lang}.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}",
                      "publisher": "Wikipedia", "type": "wikipedia"})
    return found


def brave_search(question: str, api_key: str) -> list[dict]:
    """Brave Web Search endpoint: returned snippets are excerpts, not generated answers."""
    if not api_key:
        return []
    params = urlencode({"q": question, "count": MAX_SOURCES, "safesearch": "moderate"})
    data = _request_json(f"https://api.search.brave.com/res/v1/web/search?{params}",
                         {"X-Subscription-Token": api_key})
    found = []
    for item in data.get("web", {}).get("results", [])[:MAX_SOURCES]:
        url = str(item.get("url", ""))
        if not url.startswith("https://"):
            continue
        title = _clip(str(item.get("title", "")), 160)
        snippet = _clip(str(item.get("description", "")))
        if title and snippet:
            found.append({"title": title, "snippet": snippet, "url": url,
                          "publisher": "Интернет · Brave", "type": "web"})
    return found


def search_sources(question: str, api_key: str = "", use_cache: bool = True) -> dict:
    """Search with Brave when configured, otherwise Wikipedia. Return honest status."""
    query = " ".join(question.split())[:300]
    if not query:
        return {"sources": [], "provider": "none", "status": "empty"}
    lang = _language(query)
    key = ("brave" if api_key else "wiki", lang, query.casefold())
    now = time.monotonic()
    with _cache_lock:
        cached = _cache.get(key)
        if use_cache and cached and now - cached[0] < CACHE_SECONDS:
            return {"sources": [dict(s) for s in cached[1]], "provider": "Brave Search" if api_key else "Wikipedia", "status": "ok" if cached[1] else "empty"}
    provider = "Brave Search" if api_key else "Wikipedia"
    try:
        sources = brave_search(query, api_key) if api_key else wikipedia_search(query, lang)
        # Kazakh Wikipedia has fewer admissions pages; search RU fallback only when empty.
        if not sources and not api_key and lang == "kk":
            sources = wikipedia_search(query, "ru")
    except ExternalSearchError:
        return {"sources": [], "provider": provider, "status": "unavailable"}
    with _cache_lock:
        if len(_cache) > 180:
            _cache.clear()
        _cache[key] = (now, sources)
    return {"sources": sources, "provider": provider, "status": "ok" if sources else "empty"}
