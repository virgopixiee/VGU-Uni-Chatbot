import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main

from catalogue import branch_dependencies, inspect_catalogue
from evaluate import evaluate
from evidence import digest
from integrity import PRIVATE
from maintain import load
from quarantine import MASTER, NOTICE, ROOT, claims, decisions, project
from validate import read_cases, read_corpus
from variations import generate, impact


class TeamChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, _ = read_corpus(MASTER)
        cls.book = load(ROOT / "master/curriculum.json")
        cls.pins = load(ROOT / "evidence.json")

    def test_grid_and_translations(self):
        c = inspect_catalogue(self.rows, self.pins)
        self.assertEqual(
            (c["descriptions"], c["slots"], sum(c["credits_by_term"].values())),
            (36, 31, 180),
        )
        gid = self.book["modules"][0]["group"]
        row = self.rows[gid + "_vi"]
        for replacement in [row["question"], row["answer"].replace("5 ECTS", "6 ECTS")]:
            with patch.dict(row, answer=replacement), self.assertRaises(ValueError):
                inspect_catalogue(self.rows, self.pins)
        with patch.dict(self.pins, curriculum="changed"), self.assertRaises(ValueError):
            inspect_catalogue(self.rows, self.pins)

    def test_branch_listing_change_and_recovery(self):
        urls = [self.book[k] for k in ("structure", "branch_decision")]
        pins = dict(self.pins, documents={u: digest("verified") for u in urls})
        docs = {u: {"text": "verified"} for u in urls}
        for u in urls:
            for update in ("", "changed", "verified"):
                state = {}
                branch_dependencies(
                    self.rows, pins, {**docs, u: {"text": update}}, state
                )
                blocked, groups = decisions(self.rows, state, date.today())
                for course in self.book["branch"]:
                    g = course["group"]
                    for lang in ("en", "vi", "de"):
                        r = self.rows[g + "_" + lang]
                        out = project(r, groups.get(g), date.today())
                        if update == "verified":
                            self.assertEqual(out["answer"], r["answer"])
                        else:
                            self.assertIn(NOTICE[lang], out["answer"])
                self.assertNotIn(self.book["modules"][0]["group"], groups)

    def test_module_outage_does_not_hide_unrelated_module(self):
        first, second = self.book["modules"][:2]
        gid = first["group"]
        key = claims(self.rows[gid + "_en"])[0]["claim_id"]
        _, affected = decisions(self.rows, {key: ["changed_passage"]}, date.today())
        self.assertIn(gid, affected)
        self.assertNotIn(second["group"], affected)

    def test_incremental_impact_and_variants(self):
        result = impact("cse_domestic_2026")
        self.assertEqual(len(result["calculations"]), 6)
        self.assertIn("cse_061_full_program", result["groups"])
        cases = list(generate())
        self.assertGreaterEqual(len(cases), 3000)
        self.assertEqual(
            len(cases), len({(tuple(c["history"]), c["question"]) for c in cases})
        )
        self.assertTrue(
            all(c["gold"] or c["expected_behavior"] != "answer" for c in cases)
        )
        self.assertTrue(
            {"alias", "unaccented", "follow_up", "mixed", "typing"}
            <= {c["family"] for c in cases}
        )

    def test_prior_app_load_does_not_break_workbook_benchmark(self):
        main.load_index()
        if not hasattr(main, "year1_guides"):
            self.skipTest("No separate guide in this backend")
        old = main.year1_guides
        sample = dict(
            read_cases("development")[0],
            question="What do I learn in Introduction to Programming?",
        )
        evaluate(read_corpus()[0], [sample])
        self.assertIs(main.year1_guides, old)

    def test_private_rejection(self):
        self.assertTrue(PRIVATE.search("/" + "Users" + "/example/file"))
        self.assertTrue(PRIVATE.search("access_" + "token=" + "z" * 20))
        self.assertFalse(PRIVATE.search("contact the helpdesk"))
