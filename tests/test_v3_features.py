"""Additional tests for TALAP AI v3: chat API, provenance, feedback, backups."""
import io
import re
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from app import backup, create_app, db, external_search, service
from app.bootstrap import first_run_setup


WIKI = {"sources": [{"title": "Тест материалы", "snippet": "Расталған мақала үзіндісі.",
                     "url": "https://kk.wikipedia.org/wiki/Test", "publisher": "Wikipedia", "type": "wikipedia"}],
        "provider": "Wikipedia", "status": "ok"}


class ChatApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        folder = Path(self.temp.name)
        self.app = create_app({"TESTING": True, "DATABASE": str(folder / 'app.sqlite'),
                               "BACKUP_DIR": str(folder / 'backups'), "BRAVE_API_KEY": '', "META_API_KEY": ''})
        first_run_setup(self.app, True)
        self.client = self.app.test_client()
        html = self.client.get('/chat').get_data(as_text=True)
        self.token = re.search(r'<meta name="csrf-token" content="([^"]+)"', html).group(1)

    def tearDown(self):
        self.temp.cleanup()

    def post(self, url, data):
        return self.client.post(url, json=data, headers={"X-CSRFToken": self.token})

    def test_csrf_missing_rejected(self):
        self.assertEqual(self.client.post('/api/chat', json={"question": "грант"}).status_code, 400)

    def test_local_chat_has_source_link_and_log(self):
        response = self.post('/api/chat', {"question": "Қандай құжаттар қажет?", "mode": "local"})
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data['source'], 'faq')
        self.assertTrue(data['answer'])
        self.assertEqual(data['sources'], [])
        self.assertIsInstance(data['follow_ups'], list)
        self.assertEqual(response.headers['Cache-Control'], 'no-store')
        with closing(db.connect(self.app.config['DATABASE'])) as conn:
            row = conn.execute('SELECT source, answered FROM query_log ORDER BY id DESC LIMIT 1').fetchone()
            self.assertEqual((row['source'],row['answered']), ('faq',1))

    def test_auto_local_does_not_hit_web_for_strong_answer(self):
        with patch('app.web.external_search.search_sources') as mock:
            data = self.post('/api/chat', {"question": "Қабылдау үшін қандай құжаттар қажет?", "mode": "auto"}).get_json()
        self.assertEqual(data['source'], 'faq')
        mock.assert_not_called()

    def test_explicit_internet_search_has_attribution(self):
        with patch('app.web.external_search.search_sources', return_value=WIKI):
            response = self.post('/api/chat', {"question": "Тест материалы", "mode": "web"})
        body=response.get_json()
        self.assertEqual(body['source'], 'wikipedia')
        self.assertIn('үзіндісі', body['answer'])
        self.assertEqual(body['sources'][0]['publisher'], 'Wikipedia')
        self.assertIn('ресми', body['note'])
        with closing(db.connect(self.app.config['DATABASE'])) as conn:
            row=conn.execute('SELECT source,answered FROM query_log ORDER BY id DESC LIMIT 1').fetchone()
            self.assertEqual((row['source'],row['answered']),('wikipedia',1))

    def test_auto_fallback_to_web_if_not_found(self):
        with patch('app.web.external_search.search_sources', return_value=WIKI) as mock:
            data = self.post('/api/chat', {"question": "xyzqwv", "mode": "auto"}).get_json()
        mock.assert_called_once()
        self.assertEqual(data['source'], 'wikipedia')

    def test_network_unavailable_is_not_fabricated(self):
        with patch('app.web.external_search.search_sources', return_value={"sources":[],"provider":"Wikipedia","status":"unavailable"}):
            data=self.post('/api/chat',{"question":"xyzqwv","mode":"web"}).get_json()
        self.assertEqual(data['source'],'none')
        self.assertIn('қолжетімсіз',data['answer'])
        self.assertEqual(data['sources'],[])

    def test_input_validation(self):
        for body in ({"question":""}, {"question":"a"*310}, {"question":"foo","mode":"strange"}):
            with self.subTest(body=body):
                self.assertEqual(self.post('/api/chat',body).status_code,400)

    def test_ai_requires_key(self):
        r=self.post('/api/chat',{"question":"грант","mode":"ai"})
        self.assertEqual(r.status_code,503)
        self.assertNotIn('Bearer ',r.get_data(as_text=True))

    def test_feedback_and_admin_panel(self):
        rated=self.post('/api/feedback',{'question':'Құжаттар', 'source':'faq', 'rating':1})
        self.assertEqual(rated.status_code,200)
        self.assertEqual(rated.get_json(), {'saved':True})
        with closing(db.connect(self.app.config['DATABASE'])) as conn:
            self.assertEqual(service.feedback_stats(conn)['positive'],1)
        login=self.client.post('/admin/login',data={'username':'admin','password':'admin12345','csrf_token':self.token})
        self.assertEqual(login.status_code,302)
        self.assertEqual(self.client.get('/admin/feedback').status_code,200)
        self.assertIn('Құжаттар',self.client.get('/admin/feedback').get_data(as_text=True))
        self.assertIn('Чат бағалаулары',self.client.get('/admin').get_data(as_text=True))

    def test_feedback_rejects_bad_vote_and_source(self):
        for bad in ({'question':'q','source':'faq','rating':0},{'question':'q','source':'malware','rating':1},
                    {'question':'q','source':'faq','rating':True}):
            self.assertEqual(self.post('/api/feedback',bad).status_code,400)

    def test_backup_download_and_upload(self):
        self.client.post('/admin/login',data={'username':'admin','password':'admin12345','csrf_token':self.token})
        # Successful login rotates the session and CSRF token.
        self.token = re.search(r'<meta name="csrf-token" content="([^"]+)"',
                               self.client.get('/admin/backup').get_data(as_text=True)).group(1)
        self.client.post('/admin/backup/create',data={'csrf_token':self.token})
        files=backup.list_backups(self.app.config['BACKUP_DIR'])
        self.assertEqual(len(files),1)
        name=files[0]['name']
        r=self.client.get('/admin/backup/'+name+'/download')
        self.assertEqual(r.status_code,200)
        self.assertIn('attachment;',r.headers['Content-Disposition'])
        upload=self.client.post('/admin/backup/upload',data={'csrf_token':self.token,
                                 'file':(io.BytesIO(r.data),'database.sqlite')},content_type='multipart/form-data')
        self.assertEqual(upload.status_code,302)
        self.assertEqual(len(backup.list_backups(self.app.config['BACKUP_DIR'])),2)

    def test_backup_invalid_rejected(self):
        self.client.post('/admin/login',data={'username':'admin','password':'admin12345','csrf_token':self.token})
        self.token = re.search(r'<meta name="csrf-token" content="([^"]+)"',
                               self.client.get('/admin/backup').get_data(as_text=True)).group(1)
        response=self.client.post('/admin/backup/upload',data={'csrf_token':self.token,
                'file':(io.BytesIO(b'not a sqlite database'),'bad.sqlite')},content_type='multipart/form-data')
        self.assertEqual(response.status_code,302)
        self.assertEqual(backup.list_backups(self.app.config['BACKUP_DIR']),[])
        self.assertEqual(self.client.get('/admin/backup/../../passwd/download').status_code,404)


class ExternalSearchTests(unittest.TestCase):
    def test_detect_language(self):
        self.assertEqual(external_search._language('Құжат тапсыру'), 'kk')
        self.assertEqual(external_search._language('Как поступить'), 'ru')
        self.assertEqual(external_search._language('apply university'), 'en')

    def test_wikipedia_cleans_markup(self):
        data={"query":{"search":[{"title":"A & B","snippet":"<span class=\"searchmatch\">Тақырып</span> &amp; мәтін"}]}}
        with patch('app.external_search._request_json',return_value=data):
            pages=external_search.wikipedia_search('Тақырып','kk')
        self.assertEqual(len(pages),1)
        self.assertEqual(pages[0]['snippet'],'Тақырып & мәтін')
        self.assertTrue(pages[0]['url'].startswith('https://kk.wikipedia.org/'))

    def test_brave_uses_only_https_sources(self):
        data={'web':{'results':[{'title':'Bad','description':'bad','url':'javascript:evil()'},
                                {'title':'Good','description':'Legitimate summary','url':'https://example.org/x'}]}}
        with patch('app.external_search._request_json',return_value=data) as mock:
            result=external_search.brave_search('foo','testkey')
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]['title'],'Good')
        self.assertEqual(mock.call_args.kwargs['headers'] if 'headers' in mock.call_args.kwargs else mock.call_args.args[1]['X-Subscription-Token'],'testkey')

    def test_source_cache(self):
        external_search._cache.clear()
        with patch('app.external_search.wikipedia_search',return_value=WIKI['sources']) as mock:
            external_search.search_sources('A UNIQUE SEARCH STRING 123',use_cache=True)
            external_search.search_sources('A UNIQUE SEARCH STRING 123',use_cache=True)
        mock.assert_called_once()


if __name__=='__main__':
    unittest.main()
