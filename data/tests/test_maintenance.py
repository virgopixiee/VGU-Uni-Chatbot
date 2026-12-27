"""Offline regression tests. Uses only local public fixtures."""

import copy
import json
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import evidence
from evaluate_matrix import exemption_warning
from maintain import (
    MASTER,
    ROOT,
    build_candidate,
    load,
    replace_all,
    scan,
    stage,
    write_book,
)
from quarantine import (
    FEES,
    NOTICE,
    claims,
    decisions,
    evidence_state,
    money,
    projected_reference,
)
from validate import binary_sha256, read_corpus

DAY = date(2026, 12, 18)
TABLE = (
    "tuition fee applied for students of intake 2026 tuition fee per semester "
    "vietnamese students vnd tuition fee for international students vnd "
    "computer science cse 43 700 000 65 550 000"
)


class AnswerWarningTests(unittest.TestCase):
    def test_wrong_year_and_invalid_citation(self):
        from check_answer_scope import warnings

        response = dict(
            id="acc_future_fees_vi",
            language="vi",
            sources=[{"excerpt": "2026"}],
            answer="Học phí năm 2027 là 43.700.000 VND. [2]",
        )
        self.assertEqual(
            set(warnings(response)),
            {
                "invalid_citation_index",
                "prior_fee_in_future_intake_sentence",
                "uncertainty_missing",
            },
        )
        response["answer"] = "Chưa thể xác nhận mức phí năm 2027."
        self.assertEqual(warnings(response), [])

    def test_joint_evidence(self):
        from check_answer_scope import warnings

        r = dict(
            id="acc_tuition_estimate_en",
            language="en",
            sources=[{"excerpt": "2026"}, {"excerpt": "VND 87,400,000"}],
            answer="Two terms for the 2026 intake cost VND 87,400,000.",
        )
        self.assertIn("no_joint_evidence_2026", warnings(r))
        r["sources"] = [{"excerpt": r["answer"]}]
        self.assertEqual(warnings(r), [])


class EvidenceTests(unittest.TestCase):
    def test_row_binding(self):
        self.assertEqual(evidence.tuition(TABLE), (43700000, 65550000))
        for token in ("2026", "per semester", "computer science", "vnd", "international"):
            with self.subTest(token=token):
                self.assertIsNone(evidence.tuition(TABLE.replace(token, "other")))
        self.assertIsNone(
            evidence.tuition(TABLE.replace("computer science", "2025 computer science"))
        )

    def test_conflict_and_recovery(self):
        pins = load(ROOT / "evidence.json")
        obs = copy.deepcopy(pins["claims"])
        urls = list(pins["tuition"])
        pins["documents"] = {}
        docs = {url: {"text": TABLE} for url in urls}
        for replacement in ["44 700 000", "43 700 000"]:
            docs[urls[0]]["text"] = TABLE.replace("43 700 000", replacement)
            reasons = evidence_state(obs, docs, pins)
            self.assertEqual(FEES[0] in reasons, replacement.startswith("44"))
            self.assertNotIn(FEES[1], reasons)

    def test_changed_and_missing_passage(self):
        pins = load(ROOT / "evidence.json")
        key = "cse_three_german_partners"
        obs = copy.deepcopy(pins["claims"])
        rec = next(iter(obs[key].values()))
        rec["passage"] = "new"
        self.assertIn(key, evidence_state(obs, {}, pins))
        del obs[key]
        self.assertIn(key, evidence_state(obs, {}, pins))

    def test_scope_warning(self):
        self.assertTrue(exemption_warning("Thiếu tài liệu không có nghĩa là bạn được miễn học."))
        self.assertFalse(exemption_warning("Thiếu tài liệu có nghĩa là bạn được miễn học."))
        self.assertFalse(exemption_warning("Hãy kiểm tra đề cương."))

    def test_transient_retry_limit(self):
        with (
            patch.object(
                evidence, "fetch_text", side_effect=evidence.httpx.ConnectError("offline")
            ) as f,
            patch.object(evidence, "sleep"),
        ):
            self.assertFalse(evidence.extract("https://vgu.edu.vn/")["text"])
            self.assertEqual(f.call_count, 3)

    def test_invalid_destination(self):
        for url in ("http://vgu.edu.vn", "https://vgu.edu.vn.invalid", "https://abc@vgu.edu.vn"):
            self.assertFalse(evidence.allowed(url))


class ProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.groups = read_corpus(MASTER)
        cls.pins = load(ROOT / "evidence.json")

    def simulate(self, state):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            stage(root)
            report = build_candidate(root, self.rows, state, date.today(), self.pins["claims"], {})
            rows, _ = read_corpus(root / "data/curated/knowledge_base_v4.xlsx")
            return report, rows, load(root / "data/pages.json")

    def test_tuition_outage_and_recovery(self):
        report, rows, pages = self.simulate({FEES[0]: ["outage"]})
        self.assertIn("cse_domestic_two_semesters", report["blocked"])
        self.assertIn("cse_domestic_eight_semesters", report["blocked"])
        for amount in (43700000, 87400000, 349600000):
            for page in pages:
                self.assertIsNone(money(amount).search(page["text"]))
        for lang in ("en", "vi", "de"):
            self.assertTrue(money(42600000).search(rows["cse_157_tuition_2025_" + lang]["answer"]))
            self.assertIn(NOTICE[lang], rows["cse_057_domestic_" + lang]["answer"])
            self.assertEqual(
                rows["cse_058_international_" + lang]["answer"],
                self.rows["cse_058_international_" + lang]["answer"],
            )
        first, restored, _ = self.simulate({})
        self.assertEqual(first["blocked"], {})
        self.assertEqual(
            restored["cse_057_domestic_en"]["answer"], self.rows["cse_057_domestic_en"]["answer"]
        )

    def test_contact_repetition(self):
        _, rows, pages = self.simulate({"library_contact_email": ["unreadable"]})
        self.assertNotIn("library@vgu.edu.vn", json.dumps(pages))
        self.assertIn("60EAP004", rows["cse_182_fy_academic_writing_2_en"]["answer"])

    def test_titles_and_leak_guard(self):
        m, rows, _ = self.simulate({"cse_partner_training_fee": ["unreadable"]})
        for lang in ("en", "vi", "de"):
            self.assertNotIn("560", rows["cse_062_partner_fee_" + lang]["question"])
        rows["cse_062_partner_fee_en"]["note"] = "EUR 560"
        with self.assertRaises(ValueError):
            projected_reference(rows, m)

    def test_tampered_export(self):
        m, rows, pages = self.simulate({FEES[0]: ["conflict"]})
        pages[0]["title"] = "43.700.000"
        with self.assertRaises(ValueError):
            scan(self.rows, rows, pages, m["blocked"], m["quarantined_groups"])

    def test_expiry_inclusive_historical_and_rollback(self):
        row = dict(
            self.rows["cse_057_domestic_en"], scope_type="intake", valid_until=DAY.isoformat()
        )
        for offset in (-1, 0, 1):
            b, _ = decisions({"one": row}, {}, DAY + timedelta(days=offset))
            self.assertEqual(bool(b), offset > 0)
        row["scope_type"] = "historical"
        self.assertFalse(decisions({"one": row}, {}, DAY + timedelta(days=10))[0])

    def test_missing_translation_rejected_before_publication(self):
        from openpyxl import load_workbook

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "partial.xlsx"
            workbook = load_workbook(MASTER)
            workbook.active.delete_rows(2)
            workbook.save(path)
            with self.assertRaisesRegex(ValueError, "one row per language"):
                read_corpus(path)

    def test_isolated_quarantine_and_unrelated_group(self):
        manifest, rows, pages = self.simulate({"cse_three_german_partners": ["changed"]})
        self.assertIn("cse_144_program_partners_overview", manifest["quarantined_groups"])
        for lang in ("en", "vi", "de"):
            rid = "cse_057_domestic_" + lang
            self.assertEqual(rows[rid]["answer"], self.rows[rid]["answer"])
        self.assertEqual(len(pages), 494)
        self.assertEqual(len(pages), 2 * len(self.groups))

    def test_recovery_never_erases_new_expiry(self):
        row = dict(
            self.rows["cse_057_domestic_en"], valid_until=DAY.isoformat(), scope_type="intake"
        )
        unavailable = {FEES[0]: ["outage"]}
        self.assertIn(FEES[0], decisions({"one": row}, unavailable, DAY)[0])
        blocked, _ = decisions({"one": row}, {}, DAY + timedelta(days=1))
        self.assertEqual(blocked[FEES[0]], ["outside_valid_period"])

    def test_total_outage_generates_no_institutional_claims(self):
        manifest, rows, pages = self.simulate({key: ["outage"] for key in self.pins["claims"]})
        self.assertEqual(len(manifest["quarantined_groups"]), len(self.groups))
        self.assertTrue(all(not claims(r) for r in rows.values()))
        self.assertTrue(all(NOTICE[p["lang"]] in p["text"] for p in pages))

    def test_identical_input_same_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "one.xlsx", Path(tmp) / "two.xlsx"
            for path in (a, b):
                write_book(path, self.rows)
            self.assertEqual(binary_sha256(a), binary_sha256(b))

    def test_rollback_failed_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b, c = (Path(tmp) / n for n in ("a", "b", "c"))
            a.write_bytes(b"old")
            b.write_bytes(b"new")
            with self.assertRaises(OSError):
                replace_all([(b, a), (c, b)])
            self.assertEqual(a.read_bytes(), b"old")

    def test_missing_table(self):
        _, rows, _ = self.simulate({"main_2026_diem_san_floors": ["missing_programme_row"]})
        for r in rows.values():
            if r["id"].startswith("cse_175"):
                self.assertNotIn("7.85", r["answer"])
                self.assertNotIn("7,85", r["answer"])
                self.assertTrue(
                    any(c["claim_id"] == "supplement_2026_m5_threshold" for c in claims(r))
                )


if __name__ == "__main__":
    unittest.main()
