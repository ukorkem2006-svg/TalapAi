"""V5.1 floating phone, logos, and safe Meta API smoke-test integration checks."""
import json
from http.client import HTTPResponse
from unittest.mock import MagicMock, patch

from app import create_app
from app import meta_api
from app.universities import UNIVERSITIES


def test_v51_logos_defined_for_all_universities():
    assert len(UNIVERSITIES) >= 8
    for university in UNIVERSITIES:
        assert university['logo_url'].startswith('https://')


def test_v51_home_contains_dock_form_and_fullscreen_actions(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'float.sqlite')})
    page = app.test_client().get('/')
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    for expected in ('id="floating-chat"', 'id="floating-chat-form"',
                     'id="floating-chat-expand"', 'id="floating-chat-launcher"'):
        assert expected in html


def test_v51_university_logos_visible_in_markup(tmp_path):
    app = create_app({'TESTING': True, 'DATABASE': str(tmp_path / 'uni.sqlite')})
    client = app.test_client()
    for url in ('/universities', '/universities/korkyt-ata'):
        html = client.get(url).get_data(as_text=True)
        assert 'data-uni-logo' in html
        assert 'uni-logo-fallback' in html


def test_meta_response_mock_success_without_real_key():
    class Response:
        status = 200
        def __enter__(self): return self
        def __exit__(self, *args): pass
    class Conn:
        def __init__(self, *args, **kwargs): pass
        def request(self, method, path, body, headers):
            assert method == 'POST'
            assert path == '/v1/responses'
            assert headers['Authorization'] == 'Bearer test-only-key'
            payload = json.loads(body)
            assert payload['model'] == 'muse-spark-1.3'
        def getresponse(self):
            class Stream(Response):
                def read(self, *args):
                    return json.dumps({'output': [{'type':'message', 'content':[{'type':'output_text','text':'Сәлем!'}]}]}).encode()
            return Stream()
        def close(self): pass
    with patch.object(meta_api, 'HTTPSConnection', Conn):
        assert meta_api.answer('test-only-key', 'muse-spark-1.3', 'Сәлем!', [], []) == 'Сәлем!'

import pytest


@pytest.mark.parametrize('status', [401, 403, 429])
def test_meta_status_errors_are_safe(status):
    response = MagicMock(spec=HTTPResponse)
    response.status = status
    response.__enter__.return_value = response
    with patch.object(meta_api, 'HTTPSConnection') as connection:
        connection.return_value.getresponse.return_value = response
        with pytest.raises(meta_api.MetaAPIError) as error:
            meta_api.answer('mock-private-key', meta_api.DEFAULT_MODEL, 'Сәлем!', [], [])
    assert 'mock-private-key' not in str(error.value)
    assert error.value.user_message == meta_api.STATUS_MESSAGES[status]


def test_meta_network_failure_is_reported_without_key():
    class Conn:
        def __init__(self, *args, **kwargs): pass
        def request(self, *args, **kwargs): raise OSError('network unavailable')
        def close(self): pass
    with patch.object(meta_api, 'HTTPSConnection', Conn):
        with pytest.raises(meta_api.MetaAPIError) as error:
            meta_api.answer('test-private-key', meta_api.DEFAULT_MODEL, 'Сәлем!', [], [])
    assert 'test-private-key' not in str(error.value)
    assert 'қосылу' in error.value.user_message.lower()
