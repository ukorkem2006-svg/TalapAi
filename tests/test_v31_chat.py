"""Regression checks for TALAP AI 3.1 support of real conversations."""
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import create_app, conversation
from app.bootstrap import first_run_setup


class SmalltalkTests(unittest.TestCase):
    def test_greetings_in_three_languages(self):
        for text, answer in [('Привет!', 'Привет'), ('сәлем', 'Сәлем'), ('Hello', 'Hi')]:
            with self.subTest(text=text):
                self.assertIn(answer, conversation.smalltalk_reply(text))

    def test_not_a_dictionary_definition(self):
        for text in ['Что значит привет?', 'Расскажи про слово привет',
                     'Приветствие в традициях Казахстана', 'грант как поступить']:
            self.assertIsNone(conversation.smalltalk_reply(text))

    def test_thanks_and_about(self):
        self.assertIn('Пожалуйста', conversation.smalltalk_reply('спасибо'))
        self.assertIn('чатбот', conversation.smalltalk_reply('кто ты?'))

    def test_history_bounds(self):
        invalid = [{'role':'admin','text':'secret'}, {'role':'user','text':'x' * 2000},
                   {'role':'bot','text':'hello'}, {'role':'user','text':2}]
        self.assertEqual(conversation.clean_history(invalid), [
            {'role':'user','text':'x'*700}, {'role':'bot','text':'hello'}
        ])
        self.assertEqual(conversation.clean_history('bad'), [])


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        folder = Path(self.tmp.name)
        self.app = create_app({'TESTING': True, 'DATABASE': str(folder/'faq.sqlite'),
                               'BACKUP_DIR':str(folder/'backup'), 'META_API_KEY':'test-meta-key',
                               'BRAVE_API_KEY':''})
        first_run_setup(self.app, True)
        self.client = self.app.test_client()
        self.csrf = re.search(r'<meta name="csrf-token" content="([^"]+)"',
                              self.client.get('/chat').get_data(as_text=True)).group(1)

    def tearDown(self):
        self.tmp.cleanup()

    def ask(self, text, mode='auto', history=None):
        return self.client.post('/api/chat', json={'question':text,'mode':mode,'history':history or []},
                                headers={'X-CSRFToken':self.csrf})

    def test_greeting_never_calls_wikipedia_or_meta(self):
        with patch('app.web.external_search.search_sources') as web, patch('app.web.meta_api.answer') as ai:
            response=self.ask('привет')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.get_json()['source'],'chat')
        self.assertIn('Привет',response.get_json()['answer'])
        web.assert_not_called()
        ai.assert_not_called()

    def test_meta_used_in_auto_mode_for_unmatched_question(self):
        history=[{'role':'user','text':'меня зовут Саша'}, {'role':'bot','text':'Привет, Саша!'}]
        with patch('app.web.meta_api.answer',return_value='Рад помочь, Саша!') as ai, patch('app.web.external_search.search_sources') as web:
            response=self.ask('Помнишь моё имя?',history=history)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.get_json()['source'],'ai')
        self.assertIn('Саша', response.get_json()['answer'])
        self.assertEqual(ai.call_args.args[-1], history)
        web.assert_not_called()

    def test_meta_failure_falls_back_to_web_without_hiding_error(self):
        from app.meta_api import MetaAPIError
        result={'sources':[{'type':'wikipedia','url':'https://ru.wikipedia.org/wiki/Test',
                             'snippet':'Фактические сведения','title':'Test','publisher':'Wikipedia'}],
                'provider':'Wikipedia','status':'ok'}
        with patch('app.web.meta_api.answer',side_effect=MetaAPIError('502')) as ai, patch('app.web.external_search.search_sources',return_value=result) as web:
            response=self.ask('Неизвестный вопрос о студентах')
        self.assertEqual(response.get_json()['source'],'wikipedia')
        self.assertEqual(response.status_code,200)
        ai.assert_called_once()
        web.assert_called_once()

    def test_explicit_ai_uses_meta(self):
        with patch('app.web.meta_api.answer',return_value='Здравствуйте'):
            response=self.ask('Я поступаю в колледж',mode='ai')
        self.assertEqual(response.get_json()['source'],'ai')

    def test_chat_rating_supported(self):
        self.assertEqual(self.client.post('/api/feedback',json={
            'question':'привет','source':'chat','rating':1
        },headers={'X-CSRFToken':self.csrf}).status_code,200)

    def test_chat_ui_exposes_meta_status_and_mobile_suggestions(self):
        html=self.client.get('/chat').get_data(as_text=True)
        self.assertIn('Meta AI кілті анықталды',html)
        self.assertIn('mobile-prompts-scroll',html)
        self.assertIn('Грант нәтижесі',html)
        self.assertIn('v3.1',html)

if __name__ == '__main__':
    unittest.main()
