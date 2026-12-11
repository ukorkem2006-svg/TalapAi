"""Full TALAP AI v4 scenario checks; no external API calls are necessary."""
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import admissions, create_app
from app.bootstrap import first_run_setup


class GuideLogicTest(unittest.TestCase):
    def test_guides_have_verified_official_https_links(self):
        assert len(admissions.GUIDES) >= 6
        for guide in admissions.GUIDES:
            assert len(guide['steps']) >= 3
            assert guide['links']
            for _, url, kind in guide['links']:
                assert url.startswith('https://')
                assert kind in {'ntc','egov'}
                assert any(host in url for host in ('egov.kz','testcenter.kz'))

    def test_keyword_routing_not_hijack_smalltalk_or_unknown(self):
        for text in ('привет', 'Как дела?', 'Неизвестный вопрос о студентах', 'Расскажи анекдот'):
            assert admissions.match(text) is None, text
        assert admissions.match('Как подать на грант?')['slug'] == 'grant'
        assert admissions.match('ҰБТ-ға қалай тіркелуге болады?')['slug'] == 'unt'
        assert admissions.match('Какие документы для поступления?')['slug'] == 'documents'

    def test_summary_is_procedural_not_encyclopedia(self):
        answer = admissions.summary(admissions.BY_SLUG['grant'])
        assert 'eGov' in answer
        assert '1.' in answer


class GuideRoutesTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        folder = Path(self.temp.name)
        self.app = create_app({'TESTING':True,'DATABASE':str(folder/'app.sqlite'),
                               'BACKUP_DIR':str(folder/'backups'),'META_API_KEY':''})
        first_run_setup(self.app, True)
        self.client = self.app.test_client()
        home = self.client.get('/').get_data(as_text=True)
        self.csrf = re.search(r'<meta name="csrf-token" content="([^"]+)"', home).group(1)

    def tearDown(self): self.temp.cleanup()

    def test_home_has_real_composer_quiz_and_guide(self):
        html = self.client.get('/').get_data(as_text=True)
        for text in ('id="home-chat-form"','id="quest-board"','/guides/grant','mentor-avatar.png','experience.js'):
            self.assertIn(text,html)
        self.assertIn('frame-src https://www.youtube-nocookie.com',self.client.get('/').headers['Content-Security-Policy'])

    def test_all_guides_render(self):
        self.assertIn('Қабылдауға қандай', self.client.get('/guides').get_data(as_text=True))
        for guide in admissions.GUIDES:
            r = self.client.get('/guides/'+guide['slug'])
            self.assertEqual(r.status_code, 200)
            html=r.get_data(as_text=True)
            self.assertIn(guide['title'],html)
            self.assertIn('guide-progress',html)
        self.assertEqual(self.client.get('/guides/notfound').status_code, 404)

    def test_grant_guide_has_official_service_and_video(self):
        html=self.client.get('/guides/grant').get_data(as_text=True)
        self.assertIn('beta.egov.kz/services/3070?lang=kk',html)
        self.assertIn('youtube-nocookie.com/embed/Ry2ygUGxxrY',html)
        self.assertIn('ҰБТ',html)

    def test_unt_guide_has_ntc_video(self):
        html=self.client.get('/guides/unt').get_data(as_text=True)
        self.assertIn('youtube-nocookie.com/embed/mh2F1RhyjPY',html)

    def test_guide_api_returns_actions_with_local_answer(self):
        r=self.client.post('/api/chat',json={'question':'Грантқа қалай түсуге болады?','mode':'auto'},headers={'X-CSRFToken':self.csrf})
        self.assertEqual(r.status_code,200)
        data=r.get_json()
        self.assertTrue(data['answer'])
        self.assertEqual(data['guide']['slug'],'grant')
        self.assertIn('egov.kz', data['guide']['links'][0]['url'])
        self.assertEqual(data['guide']['video']['id'], 'Ry2ygUGxxrY')

    def test_non_admission_chat_still_uses_general_model(self):
        with patch('app.web.meta_api.answer',return_value='Тест жауап') as ai:
            self.app.config['META_API_KEY']='test-key'
            r=self.client.post('/api/chat',json={'question':'Расскажи о солнечной системе','mode':'auto'},headers={'X-CSRFToken':self.csrf})
        self.assertEqual(r.get_json()['source'],'ai')
        self.assertIsNone(r.get_json()['guide'])
        ai.assert_called_once()
