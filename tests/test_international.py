from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from app import create_app, service
from tests.base import DbTestCase


class InternationalGuideTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        app = create_app({
            'TESTING': True,
            'DATABASE': str(Path(directory.name) / 'guide.sqlite'),
        })
        self.client = app.test_client()

    def test_guide_is_linked_from_the_guide_catalog(self):
        html = self.client.get('/guides').get_data(as_text=True)
        self.assertRegex(html, r'<a class="guide-tile [^"]+" href="/guides/study-abroad"')

    def test_bilingual_guide_has_official_sources(self):
        for suffix, lang, title in (
            ('', 'kk', 'Шетелде оқу'),
            ('?lang=ru', 'ru', 'Учёба за рубежом'),
            ('?lang=unrecognized', 'kk', 'Шетелде оқу'),
        ):
            with self.subTest(lang=lang, url=suffix):
                response = self.client.get(f'/guides/study-abroad{suffix}')
                self.assertEqual(response.status_code, 200)
                html = response.get_data(as_text=True)
                self.assertIn(f'lang="{lang}"', html)
                self.assertIn(f'<h1>{title}</h1>', html)
                for domain in ('www.ox.ac.uk', 'www.uni-assist.de', 'www.commonapp.org',
                               'you.ubc.ca', 'apu-admissions.jp', 'www.studyinjapan.go.jp',
                               'www.gov.kz', 'beta.egov.kz'):
                    self.assertIn(f'href="https://{domain}/', html)


class InternationalFaqTests(DbTestCase):
    def test_faq_search_finds_admissions_answers_in_both_languages(self):
        self.load_seed()
        for query, expected in (
            ('Германияға түсу үшін uni-assist керек пе?', 'VPD'),
            ('Как подать документы в Оксфорд из Казахстана?', 'UCAS'),
            ('Қазақстаннан MEXT бакалавриат стипендиясына қалай өтініш беремін?', 'елшілігінің'),
            ('Нужен ли ЕНТ для поступления за границу?', 'страны и программы'),
            ('Германия уни ассист перевод', 'нотариус'),
            ('Как поступить за рубеж?', 'International Admissions'),
            ('Жапонияда оқу гранты MEXT', 'елшілігінің'),
            ('mext грант япония', 'посольства Японии'),
            ('Можно ли после школы получить «Болашак» на бакалавриат?', 'отдельный конкурс'),
        ):
            with self.subTest(query=query):
                results = service.search(self.conn, query)
                self.assertTrue(results)
                self.assertIn(expected, results[0]['answer'])
