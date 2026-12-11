"""TALAP v5: safe university reference, education knowledge, and playful chat."""
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import create_app, db, universities, conversation, meta_api
from app.bootstrap import first_run_setup
from tests.base import SEED_COUNT

ROOT = Path(__file__).resolve().parents[1]


class UniversityDataTest(unittest.TestCase):
    def test_directory_entries_unique_valid_sites(self):
        self.assertEqual(len(universities.UNIVERSITIES), 8)
        self.assertEqual(len(universities.BY_SLUG), 8)
        for school in universities.UNIVERSITIES:
            self.assertTrue(school['site'].startswith('https://'))
            self.assertTrue(school['admission'].startswith('https://'))
            self.assertTrue(school['areas'])

    def test_korkyt_verified_source_links(self):
        school = universities.BY_SLUG['korkyt-ata']
        self.assertEqual(school['city'], 'Қызылорда')
        self.assertTrue(any('147' in pair[0] for pair in school['stats']))
        self.assertTrue(all(x[1].startswith('https://korkyt.edu.kz/') for x in school['sources']))
        self.assertGreaterEqual(len(school['gallery']), 3)

    def test_match_explicit_only(self):
        for term in ('Коркыт Ата университет', 'Қорқыт Ата университеті', 'Korkyt Ata'):
            self.assertEqual(universities.match_question(term)['slug'], 'korkyt-ata')
        for term in ('Привет', 'Какие есть университеты?', 'Расскажи про физику'):
            self.assertIsNone(universities.match_question(term))

    def test_smalltalk_generalized(self):
        self.assertIn('учёб', conversation.smalltalk_reply('привет'))
        self.assertIn('лет', conversation.smalltalk_reply('сколько тебе лет'))
        self.assertIn('Преподаватель', conversation.smalltalk_reply('Расскажи анекдот'))
        self.assertIn('университет', conversation.smalltalk_reply('Как тебя зовут?'))

    def test_no_meta_key_in_example(self):
        example=(ROOT/'.env.example').read_text(encoding='utf-8')
        self.assertIn('META_API_KEY=', example)
        self.assertNotRegex(example, r'LLM_\d{8,}')
        self.assertIn('.env', (ROOT/'.gitignore').read_text(encoding='utf-8').splitlines())

    def test_seed_keeps_core_areas_and_expands_admissions(self):
        data=json.loads((ROOT/'data/faq_seed.json').read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(data['categories']),23)
        self.assertGreaterEqual(sum(len(c['faq']) for c in data['categories']),242)

    def test_sync_never_overwrites_admin_edits(self):
        with tempfile.TemporaryDirectory() as temp:
            conn=db.connect(Path(temp)/'x.sqlite')
            db.init_db(conn);db.sync_seed(conn,ROOT/'data/faq_seed.json')
            conn.execute("UPDATE faq SET answer='MY CUSTOM ANSWER' WHERE id=1")
            conn.commit()
            self.assertEqual(db.sync_seed(conn,ROOT/'data/faq_seed.json'),0)
            self.assertEqual(conn.execute('SELECT answer FROM faq WHERE id=1').fetchone()[0],'MY CUSTOM ANSWER')
            conn.close()


class UniversityRoutesTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        folder=Path(self.temp.name)
        self.app=create_app({'TESTING':True,'DATABASE':str(folder/'db.sqlite'),
                             'BACKUP_DIR':str(folder/'backups'),'META_API_KEY':''})
        first_run_setup(self.app,True)
        self.client=self.app.test_client()
        home=self.client.get('/').get_data(as_text=True)
        self.token=re.search(r'<meta name="csrf-token" content="([^"]+)"',home).group(1)

    def tearDown(self): self.temp.cleanup()

    def post_chat(self,text):
        return self.client.post('/api/chat',json={'question':text,'mode':'auto'},headers={'X-CSRFToken':self.token})

    def test_new_pages_and_404(self):
        for url in ('/universities','/universities/korkyt-ata','/universities/aitu','/play'):
            self.assertEqual(self.client.get(url).status_code,200,url)
        self.assertEqual(self.client.get('/universities/invalid-uni').status_code,404)
        self.assertIn('university-search', self.client.get('/universities').get_data(as_text=True))

    def test_main_page_embedded_bot_and_campus(self):
        html=self.client.get('/').get_data(as_text=True)
        for item in ('id="home-chat-form"','/universities/korkyt-ata','/play','TALAP PLAYGROUND',f'{SEED_COUNT}+'):
            self.assertIn(item,html)

    def test_korkyt_gallery_and_sources_present(self):
        html=self.client.get('/universities/korkyt-ata').get_data(as_text=True)
        for item in ('147','11 500','https://korkyt.edu.kz/','campus-note','Ресми'):
            self.assertIn(item,html)
        self.assertIn('img-src',self.client.get('/universities/korkyt-ata').headers['Content-Security-Policy'])

    def test_play_has_all_four_interactive_modes(self):
        html=self.client.get('/play').get_data(as_text=True)
        for item in ('data-play-tab="career"','data-play-tab="flash"','data-play-tab="quiz"','data-play-tab="quest"','play.js'):
            self.assertIn(item,html)

    def test_university_chat_uses_official_link(self):
        data=self.post_chat('Расскажи про университет Коркыт Ата').get_json()
        self.assertEqual(data['source'],'university')
        self.assertIn('korkyt.edu.kz',data['sources'][0]['url'])
        self.assertIn('147',data['answer'])

    def test_admissions_question_about_university_gets_procedure_and_official_link(self):
        for question, slug, expected in (
            ('Как поступить в университет Коркыт Ата?', 'apply', 'Подайте заявление'),
            ('Қорқыт Ата университетіне қандай құжаттар керек?', 'documents', 'құжаттарды тіркеп'),
        ):
            with self.subTest(question=question):
                data = self.post_chat(question).get_json()
                self.assertEqual(data['source'], 'guide')
                self.assertEqual(data['guide']['slug'], slug)
                self.assertIn(expected, data['answer'])
                self.assertEqual(data['sources'][0]['url'], universities.BY_SLUG['korkyt-ata']['admission'])

    def test_grant_dates_after_exam_use_the_grant_service(self):
        with patch('app.web.meta_api.answer') as model, patch('app.web.external_search.search_sources') as web:
            data = self.post_chat('Когда подавать на грант после ЕНТ в 2027 году?').get_json()
        self.assertEqual(data['source'], 'guide')
        self.assertEqual(data['guide']['slug'], 'grant')
        self.assertIn('приёмную кампанию', data['answer'])
        self.assertEqual(data['sources'][0]['url'], 'https://beta.egov.kz/services/3070?lang=kk')
        model.assert_not_called()
        web.assert_not_called()

    def test_follow_up_keeps_the_selected_university(self):
        history = [{'role': 'user', 'text': 'Расскажи про университет Коркыт Ата'}]
        data = self.client.post(
            '/api/chat', json={'question': 'А сколько стоит обучение?', 'history': history},
            headers={'X-CSRFToken': self.token},
        ).get_json()
        self.assertEqual(data['source'], 'guide')
        self.assertEqual(data['sources'][0]['url'], universities.BY_SLUG['korkyt-ata']['admission'])
        self.assertIn('приёмную кампанию', data['answer'])

    def test_muse_does_not_receive_uncertain_faq_matches(self):
        self.app.config['META_API_KEY'] = 'dummy-test-key'
        with patch('app.web.service.ask', return_value={'results': [{'score': 0.3}]}), \
             patch('app.web.meta_api.answer', return_value='Тест') as model:
            data = self.post_chat('Объясни мне теорию относительности').get_json()
        self.assertEqual(model.call_args.args[3], [])
        self.assertEqual(data['source'], 'ai')
        self.assertTrue(data['note'])

    def test_plan_and_comparison_use_directory_entries(self):
        planner = self.client.get('/planner').get_data(as_text=True)
        self.assertIn('data-saved-school="korkyt-ata"', planner)
        self.assertIn('id="timer-display"', planner)
        picker = self.client.get('/universities/compare?pick=korkyt-ata')
        self.assertEqual(picker.status_code, 200)
        self.assertIn('value="korkyt-ata" checked', picker.get_data(as_text=True))
        response = self.client.get('/universities/compare?university=korkyt-ata&university=aitu')
        self.assertEqual(response.status_code, 200)
        self.assertIn('<table class="comparison-table">', response.get_data(as_text=True))
        self.assertIn(universities.BY_SLUG['aitu']['admission'], response.get_data(as_text=True))
        invalid = self.client.get('/universities/compare?university=aitu&university=unknown')
        self.assertEqual(invalid.status_code, 400)

    def test_general_question_uses_meta_mock(self):
        self.app.config['META_API_KEY']='dummy-test-key'
        with patch('app.web.meta_api.answer',return_value='Конечно! Это тестовый ответ 😄') as model:
            data=self.post_chat('Объясни мне теорию относительности').get_json()
        self.assertEqual(data['source'],'ai')
        self.assertIn('Конечно',data['answer'])
        model.assert_called_once()

    def test_humor_without_meta_or_wikipedia(self):
        with patch('app.web.external_search.search_sources') as internet:
            data=self.post_chat('Расскажи анекдот').get_json()
        self.assertEqual(data['source'],'chat')
        self.assertIn('Преподаватель',data['answer'])
        internet.assert_not_called()


if __name__=='__main__': unittest.main()
