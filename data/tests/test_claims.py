"""Regression tests for numerical and scope failures found during the audit."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from quality import contains_integer, quality_issues, scoped_claim_issues
from validate import read_corpus


class ClaimIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus, cls.groups = read_corpus()

    def test_known_mutations(self):
        for number, correct, wrong in [
            (57, "43,700,000", "99,700,000"),
            (58, "65,550,000", "45,550,000"),
            (60, "87,400,000", "87,000,000"),
            (67, "better than", "at least"),
            (119, "218", "888"),
            (125, "150", "200"),
            (129, "three days", "ten days"),
        ]:
            with self.subTest(group=number):
                rows = deepcopy(self.corpus)
                rid = next(r for r in rows if r.startswith(f"cse_{number:03}_") and r.endswith("_en"))
                self.assertIn(correct, rows[rid]["answer"])
                rows[rid]["answer"] = rows[rid]["answer"].replace(correct, wrong)
                self.assertIn(rid, scoped_claim_issues(rows)["claim_answer_mismatch"])

    def test_multilingual_currency_formatting_and_boundaries(self):
        for display in ["43,700,000 VND", "43.700.000 đồng", "43 700 000 VND"]:
            self.assertTrue(contains_integer(display, 43700000))
        self.assertFalse(contains_integer("143,700,000 VND", 43700000))
        self.assertFalse(contains_integer("3.5 days", 3))

    def test_single_year_in_two_cohort_comparison(self):
        rows = deepcopy(self.corpus)
        rid = "cse_157_tuition_2025_en"
        rows[rid]["year"] = 2025
        self.assertIn(rid, quality_issues(rows, self.groups)["misleading_multi_year"])

    def test_unsupported_official_currency_exception(self):
        rows = deepcopy(self.corpus)
        rid = "cse_058_international_en"
        rows[rid]["answer"] = rows[rid]["answer"].replace(" and students from German exchange partner universities", "")
        self.assertIn(rid, scoped_claim_issues(rows)["claim_answer_mismatch"])
