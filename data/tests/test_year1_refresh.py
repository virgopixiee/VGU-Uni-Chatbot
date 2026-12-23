"""Exercise actual projection, quarantine and recovery using pinned observations."""
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from maintain import MASTER, ROOT, build_candidate, load, read_corpus, stage

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.pages import deserialize_pages
from backend.year1 import load_guide, study_sources


class GuideRefreshTests(unittest.TestCase):
    def test_refresh_withdrawal_and_recovery(self):
        corpus, _ = read_corpus(MASTER)
        pins = load(ROOT / "evidence.json")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stage(root)
            path = root / "data/year1.json"
            source = root / "data/maintenance/master/year1.json"

            def refresh(state, verified=True):
                report = build_candidate(root, corpus, state, date.today(), pins["claims"],
                                         {}, regulation_ok=verified)
                pages = deserialize_pages(load(root / "data/pages.json"))
                return report["year1"], load_guide(path, pages), pages

            before, guides, original = refresh({})
            self.assertEqual(len(guides["en"]["topics"]), 10)
            blocked, guides, pages = refresh({"fy_60sci025_python_emphasis": ["outage"]})
            self.assertEqual(set(blocked["withheld"]), {"programming", "overview"})
            self.assertNotIn("programming", load(path)["topics"])
            for q in ("Intro to Programming", "Nhập môn lập trình", "Năm nhất học gì?"):
                self.assertIsNone(study_sources(q, guides))
            self.assertTrue(study_sources("Exploring CS", guides))
            self.assertIsNone(study_sources("Compare Intro to Programming and Exploring CS", guides))
            self.assertFalse(load_guide(path, original))
            missing, guides, _ = refresh({"moodle_60sci003_listing": ["missing"]}, False)
            self.assertEqual(len(missing["withheld"]), 10)
            self.assertFalse(study_sources("60SCI003", guides))
            recovered, guides, pages = refresh({})
            self.assertEqual(recovered, before)
            self.assertTrue(study_sources("Nhập môn lập trình", guides))
            path.write_text("{}")
            self.assertFalse(load_guide(path, pages))
            source.write_text("{}")
            with self.assertRaisesRegex(ValueError, "Year 1 source"):
                refresh({})
