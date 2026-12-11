"""Profession previews on the public careers page."""
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app import create_app


class PreviewMarkup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.players = []
        self.photos = []
        self.previews = []
        self.links = set()
        self.panels = set()

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "iframe" and "data-profession-video" in attributes:
            self.players.append(attributes)
        if tag == "img" and "data-profession-photo" in attributes:
            self.photos.append(attributes)
        if tag == "details" and "data-profession-preview" in attributes:
            self.previews.append(attributes)
        if tag == "a" and attributes.get("href", "").startswith("#profession-"):
            self.links.add(attributes["href"][1:])
        if tag == "div" and attributes.get("id", "").startswith("profession-"):
            self.panels.add(attributes["id"])


class ProfessionPreviewTest(unittest.TestCase):
    def test_career_examples_include_accessible_embedded_media(self):
        with TemporaryDirectory() as directory:
            app = create_app({"TESTING": True, "DATABASE": str(Path(directory) / "test.sqlite")})
            client = app.test_client()
            page = client.get("/careers")
            markup = PreviewMarkup()
            markup.feed(page.get_data(as_text=True))

            self.assertEqual(page.status_code, 200)
            self.assertEqual(markup.links, markup.panels)
            self.assertIn("profession-teacher", markup.panels)
            self.assertEqual(len(markup.previews), 7)
            self.assertEqual(len(markup.players), len(markup.previews))
            self.assertEqual(len(markup.photos), len(markup.previews))
            self.assertIn("frame-src https://www.youtube-nocookie.com", page.headers["Content-Security-Policy"])
            for player in markup.players:
                self.assertTrue(player["title"])
                self.assertTrue(player["src"].startswith("https://www.youtube-nocookie.com/embed/"))
                self.assertEqual(player["loading"], "lazy")
                self.assertEqual(player["referrerpolicy"], "strict-origin-when-cross-origin")
            for photo in markup.photos:
                self.assertTrue(photo["alt"])
                with client.get(photo["src"]) as response:
                    self.assertEqual(response.status_code, 200)
                    self.assertTrue(response.content_type.startswith("image/"))
