import unittest
from unittest.mock import patch

import main
from backend.year1 import load_guide, study_sources


class YearOneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = main.load_saved_pages()
        cls.path = main.data_path.with_name("year1.json")
        cls.guides = load_guide(cls.path, cls.pages)

    def test_all_subjects_in_both_languages(self):
        for lang, question in (("vi", "{} học gì?"), ("en", "What will I learn in {}?")):
            topics = self.guides[lang]["topics"]
            self.assertEqual(len(topics), 10)
            for key, topic in topics.items():
                if key == "overview":
                    continue
                with self.subTest(key=key, lang=lang):
                    route, hits = study_sources(question.format(topic["titles"][lang]), self.guides)
                    self.assertEqual(route, lang)
                    self.assertEqual(hits[0].excerpt, topic[lang])
                    self.assertTrue(all(h.page.lang == lang for h in hits))
                    self.assertLessEqual(len(hits), 2)

    def test_source_boundaries(self):
        _, hits = study_sources("60SCI003", self.guides)
        self.assertIn("may vary", hits[0].excerpt)
        self.assertFalse(hits[0].page.url)
        _, hits = study_sources("Intro to Programming", self.guides)
        self.assertIn("Python", hits[0].excerpt)
        self.assertIn("loops", hits[1].excerpt)
        self.assertFalse(hits[1].page.url)
        self.assertFalse(load_guide(self.path, []))
        self.assertFalse(load_guide(self.path.with_name("missing.json"), self.pages))

    def test_overview_and_aliases(self):
        for q, lang, word in [
            ("What will I study in year 1?", "en", "Python"),
            ("Nam nhat CSE hoc nhung gi?", "vi", "thuật toán"),
            ("Năm đại cương học gì?", "vi", "tiếng Anh"),
            ("nhap mon lap trinh hoc gi", "vi", "Python"),
            ("What does Exploring CS cover?", "en", "networks"),
            ("Môn 60SCI003 dạy gì?", "vi", "xác suất"),
            ("What will I learn in English for CS?", "en", "technical"),
        ]:
            route, hits = study_sources(q, self.guides)
            self.assertEqual(lang, route)
            self.assertIn(word, hits[0].excerpt)

    def test_preserve_normal_search(self):
        for q in ("What are the fees for the first year?", "Học phí năm nhất học kỳ 1?",
                  "Is Exploring CS mandatory?", "60SCI003 exam topics", "Miễn học tiếng Đức?",
                  "Can I skip Introduction to Programming?", "What is the first year schedule?",
                  "Tài liệu công khai về môn 60SCI003", "What do I learn after Foundation Year?"):
            self.assertIsNone(study_sources(q, self.guides), q)

    def test_chat_with_history(self):
        history = [main.ChatTurn(role="user", content="I'm in CSE"),
                   main.ChatTurn(role="assistant", content="OK\n\n**Sources:**\n- example")]
        with patch.object(main, "pages", self.pages), patch.object(main, "year1_guides", self.guides), \
                patch.object(main, "answer_question", return_value="Python [1]") as model:
            result = main.chat(main.ChatRequest(message="Intro to Programming", history=history))
        self.assertEqual(model.call_args.args[-1], [("user", "I'm in CSE"), ("assistant", "OK")])
        self.assertIn("**Sources:**", result["answer"])
        self.assertIn("#page=17", result["answer"])
        self.assertEqual(len(result["sources"]), 2)

    def test_direct_study_answers_preserve_scope(self):
        with patch.object(main, "pages", self.pages), patch.object(main, "year1_guides", self.guides), \
                patch("backend.llm.httpx.post") as post:
            for lang, question in (("vi", "{} học gì?"), ("en", "What will I learn in {}?")):
                for key, topic in self.guides[lang]["topics"].items():
                    title = topic["titles"][lang]
                    if key == "overview":
                        title = "Năm nhất CSE" if lang == "vi" else "year 1"
                    result = main.chat(main.ChatRequest(message=question.format(title)))
                    self.assertIn(topic[lang], result["answer"])
                    if "examples" in topic:
                        self.assertIn(topic["examples"][lang], result["answer"])
                    self.assertEqual(result["language"], lang)
            post.assert_not_called()

    def test_class_notes_need_no_inference_or_public_link(self):
        with patch.object(main, "pages", self.pages), patch.object(main, "year1_guides", self.guides), \
                patch("backend.llm.httpx.post") as post:
            answer = main.chat(main.ChatRequest(message="What will I learn in Applied Maths for CS?"))
        post.assert_not_called()
        self.assertIn("normal distribution", answer["answer"])
        self.assertIn("vary by cohort", answer["answer"])
        self.assertNotIn("URL", answer["answer"])
