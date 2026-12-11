import re

from app import create_app


def test_grant_quiz_scores_answers_and_supports_retry(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "quiz.sqlite")})
    client = app.test_client()
    href = '/admission/grant-quiz'
    for url in ('/', '/admission', '/guides/grant', '/chat'):
        assert f'href="{href}"' in client.get(url).get_data(as_text=True)
    page = client.get(href).get_data(as_text=True)
    token = re.search(r'<meta name="csrf-token" content="([^"]+)"', page).group(1)
    assert 'name="question-5"' in page
    assert 'id="grant-result"' not in page

    incomplete = client.post(href, data={'csrf_token': token, 'question-1': '1'})
    assert incomplete.status_code == 422
    assert 'role="alert"' in incomplete.get_data(as_text=True)

    choices = ['1', '0', '2', '1', '0']
    answers = {f'question-{index}': value for index, value in enumerate(choices, 1)}
    assert client.post(href, data=answers).status_code == 400
    result = client.post(href, data={'csrf_token': token, **answers})
    html = result.get_data(as_text=True)
    assert result.status_code == 200
    assert html.count('data-quiz-correct="true"') == 5
    assert '5 / 5' in html
    assert 'beta.egov.kz/services/3070' in html

    answers['question-3'] = '0'
    mixed = client.post(href, data={'csrf_token': token, **answers}).get_data(as_text=True)
    assert '4 / 5' in mixed and 'data-quiz-correct="false"' in mixed
    assert 'id="grant-result"' not in client.get(href).get_data(as_text=True)
