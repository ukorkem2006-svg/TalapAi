import re
from unittest.mock import patch

import pytest

from app import create_app, db, service


@pytest.fixture
def portal(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "portal.sqlite"),
                      "META_API_KEY": "fake-test-only", "BRAVE_API_KEY": ""})
    conn = db.connect(app.config["DATABASE"])
    try:
        category = service.create_category(conn, "Стипендия для академического обмена")
        service.create_faq(conn, category, "Как подготовиться к обмену?", "Начните с отдела мобильности.",
                           "обмен академический мобильность")
        service.create_faq(conn, category, "Где взять транскрипт?", "Закажите транскрипт в офисе регистратора.",
                           "транскрипт регистратор")
    finally:
        conn.close()
    client = app.test_client()
    home = client.get('/').get_data(as_text=True)
    token = re.search(r'<meta name="csrf-token" content="([^"]+)"', home).group(1)
    return client, token


def test_faq_continues_conversation_inline_without_links(portal):
    client, token = portal

    def send(question, history=()):
        response = client.post('/api/chat', json={'question': question, 'history': list(history)},
                               headers={'X-CSRFToken': token})
        assert response.status_code == 200
        return response.get_json()

    first_question = 'Как подготовиться к обмену?'
    with patch('app.web.meta_api.answer') as muse, patch('app.web.external_search.search_sources') as web:
        first = send(first_question)
        assert first['answer'] == 'Начните с отдела мобильности.'
        assert first['source'] == 'faq' and first['sources'] == []
        assert first['follow_ups'] == ['Где взять транскрипт?']

        detail = send('Расскажи подробнее', [{'role': 'user', 'text': first_question},
                                           {'role': 'bot', 'text': first['answer']}])
        assert detail['source'] == 'faq'
        assert 'Закажите транскрипт в офисе регистратора.' in detail['answer']
        assert detail['sources'] == []
        muse.assert_not_called()
        web.assert_not_called()

    rendered = client.get('/chat', query_string={'q': first_question}).get_data(as_text=True)
    assert first['answer'] in rendered
    assert 'href="/faq/' not in rendered


def test_chat_feedback_accepts_guide_and_university_answers(portal):
    client, token = portal
    for source in ('guide', 'university'):
        response = client.post('/api/feedback', json={'question': 'Қалай түсемін?', 'source': source, 'rating': 1},
                               headers={'X-CSRFToken': token})
        assert response.status_code == 200


def test_chat_asks_for_context_before_guessing_a_score(portal):
    client, token = portal
    with patch('app.web.meta_api.answer') as muse, patch('app.web.external_search.search_sources') as web:
        response = client.post('/api/chat', json={'question': 'Сколько баллов нужно?'},
                               headers={'X-CSRFToken': token})
        assert 'Уточните вуз, программу и год поступления' in response.get_json()['answer']
        muse.assert_not_called()
        web.assert_not_called()


def test_grant_alternatives_and_certificate_are_available_without_meta(portal):
    client, token = portal
    page = client.get('/').get_data(as_text=True)
    assert 'id="site-language"' in page and 'id="site-theme"' in page and 'id="site-reading"' in page
    assert 'https://certificate.testcenter.kz/' in client.get('/admission').get_data(as_text=True)
    with patch('app.web.meta_api.answer') as muse:
        result = client.post('/api/chat', json={'question': 'Что делать, если не получил грант?'},
                             headers={'X-CSRFToken': token}).get_json()
        assert 'платного поступления' in result['answer']
        assert result['source'] == 'guide'
        muse.assert_not_called()
