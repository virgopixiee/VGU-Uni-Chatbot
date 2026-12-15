import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_sources import classify
from evaluate import claim_matches, evaluate, load_pages, wilson
from evaluate_answers import summarize
from quality import calculation_valid, claim_source_allowed, parse_date
from validate import normalized, read_cases, read_corpus, validate_evaluation, validate_item


class QualityTests(unittest.TestCase):
    def test_alternatives_and_document_identity(self):
        claims = [
            {"alternatives": [
                {"doc_id": "first", "spans": [{"text": "some fact"}]},
                {"doc_id": "second", "spans": [{"text": "equivalent fact"}]},
            ]},
            {"alternatives": [{"doc_id": "third", "spans": [{"text": "scope 2026"}]}]},
        ]
        self.assertEqual(claim_matches(claims, [
            ("wrong-id", "some fact"), ("second", "equivalent fact"), ("third", "scope 2025")
        ]), [True, False])

    def test_wrong_span_is_rejected(self):
        row = {"id": "r", "answer": "require 50", "language": "en", "group_id": "g"}
        with self.assertRaisesRegex(ValueError, "does not match"):
            validate_item({"doc_id": "r", "spans": [{"start": 8, "end": 10, "text": "90"}]},
                          {"r": row}, {"language": "en", "query_id": "q", "acceptable_groups": ["g"]})

    def test_arithmetic_and_dates(self):
        entry = dict(operation="multiply", operands=[43700000, 2], result=87400000, unit="VND",
                     assumptions="Two semesters at the same rate")
        self.assertTrue(calculation_valid(entry))
        self.assertFalse(calculation_valid(dict(entry, result=349600000)))
        self.assertFalse(calculation_valid(dict(entry, operands=["NaN", 2])))
        with self.assertRaises(ValueError):
            parse_date("20261215")

    def test_source_is_not_verified_by_a_200(self):
        site = "https://vgu.edu.vn/abc"
        page = b"<main>Fee schedule " + b"section " * 50 + b"</main>"
        state, fingerprint = classify(page, "text/html", 200, site, ["fee schedule"])
        self.assertEqual(state, "accessible")
        self.assertNotEqual(fingerprint, classify(page.replace(b"Fee", b"Term"), "text/html", 200, site)[1])
        self.assertEqual(classify(page, "text/html", 200, site, ["mandatory table"])[0], "locator_unmatched")
        self.assertEqual(classify(b"<p>{txtnoidung|decodeHtml}</p>", "text/html", 200, site)[0], "manual_render")
        self.assertEqual(classify(page, "text/html", 404, site)[0], "missing")
        self.assertEqual(classify(page, "text/html", 200, "https://example.org")[0], "unexpected_destination")

    def test_answer_refusal_requires_grade(self):
        report = {"records": [{"case_id": "r", "attempt": 1, "expected_behavior": "clarify",
                              "critical": True, "invalid_citations": []}]}
        self.assertEqual(summarize(report, [])["ungraded"], 1)
        grade = dict(case_id="r", attempt=1, correct=False, complete=False, critical_fabrication=False,
                     behavior_correct=False, scope_correct=False, citations_supported=0, citations_total=0)
        self.assertEqual(summarize(report, [grade])["critical_wrong_behavior"], 1)

    def test_vietnamese_funding_and_exchange_regression(self):
        corpus, _ = read_corpus()
        wanted = {
            "q_nat_03": "cse_147_scholarship_policy_vi",
            "dev_69_vi": "cse_069_opportunity_vi",
            "workflow_147_vi": "cse_147_scholarship_policy_vi",
        }
        cases = [case for suite in ("eval", "development") for case in read_cases(suite)
                 if case["query_id"] in wanted]
        report = evaluate(corpus, cases)
        self.assertEqual(len(report["cases"]), len(wanted))
        for record in report["cases"]:
            with self.subTest(query=record["query_id"]):
                self.assertEqual(record["actual_language"], "vi")
                self.assertEqual(record["missing_claims"], [])
                self.assertIn(wanted[record["query_id"]], record["ranked_ids"])

    def test_claim_links_must_be_explicit_and_official(self):
        row = {
            "source": "https://vgu.edu.vn/decision",
            "answer": "See https://vgu.edu.vn/course and https://vgu.edu.vn.evil.example/course.",
        }
        self.assertTrue(claim_source_allowed(row, "https://vgu.edu.vn/course"))
        self.assertTrue(claim_source_allowed(row, row["source"]))
        self.assertFalse(claim_source_allowed(row, "https://vgu.edu.vn/elsewhere"))
        self.assertFalse(claim_source_allowed(row, "https://vgu.edu.vn.evil.example/course"))

    def test_development_represents_all_groups_in_all_languages(self):
        _, groups = read_corpus()
        covered = {(case.get("target_group"), case["language"])
                   for case in read_cases("development")
                   if case["answerability"] == "answerable"
                   and case.get("target_group") in case["acceptable_groups"]}
        self.assertEqual({(group, lang) for group in groups for lang in ("de", "en", "vi")} - covered,
                         set())

    def test_real_workbook_and_ingestion(self):
        corpus, groups = read_corpus()
        self.assertGreater(len(corpus), 0)
        self.assertEqual(validate_evaluation(corpus, groups)["acceptance"][0], 72)
        bundle = load_pages(corpus)
        self.assertEqual(len(bundle[0]), len(corpus))
        cases = read_cases("acceptance")
        one = evaluate(corpus, cases, bundle, seed=2)
        self.assertEqual(one, evaluate(corpus, cases, bundle, seed=2))
        self.assertEqual(one["languages"]["vi"]["cases"], 24)
        self.assertIsNone(wilson(0, 0))
        self.assertEqual(normalized("V-ETEST 75/100"), "v etest 75 100")


if __name__ == "__main__":
    unittest.main()
