import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import main
from backend.pages import deserialize_pages
from scripts.build_pages import sheet_pages


class PilotChatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = deserialize_pages(sheet_pages())
        cls.client = TestClient(main.app)

    def setUp(self):
        languages = {lang: [p for p in self.pages if p.lang == lang] for lang in ("vi", "en")}
        self.enterContext(patch.object(main, "pages", self.pages))
        self.enterContext(patch.object(main, "pages_by_lang", languages))

    def test_curated_questions(self):
        for question, language in [("ngành cse thì học gì", "vi"), ("What will I study in CSE?", "en")]:
            data = self.client.post("/chat", json={"question": question}).json()
            self.assertEqual(data["language"], language)
            self.assertEqual(len(data["sources"]), 1)
            self.assertEqual(data["answer"], data["sources"][0]["excerpt"])

    def test_cutoff_needs_context(self):
        data = self.client.post("/chat", json={"message": "điểm chuẩn ngành cse"}).json()
        self.assertIn("TestAS", data["answer"])
        self.assertEqual(data["sources"], [])

    def test_out_of_scope(self):
        data = self.client.post("/chat", json={"message": "michael jordan la ai"}).json()
        self.assertEqual(data["sources"], [])

    def test_missing_index(self):
        with patch.object(main, "pages", []):
            self.assertEqual(self.client.post("/chat", json={"message": "CSE?"}).status_code, 409)

    def test_provider_failure(self):
        with patch.object(main, "answer_question", side_effect=RuntimeError("offline")):
            data = self.client.post("/chat", json={"message": "Tell me about CSE admissions routes"}).json()
        self.assertTrue(data["answer"])
        self.assertEqual(data["sources"], [])
