"""Release source review requires current, pinned and complete evidence."""
from datetime import date
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import audit_sources
from check_release import (
    accepted_manual_sources,
    current_source_report,
    expiring_manual_checks,
    source_monitoring_status,
)


class ManualSourceChecks(unittest.TestCase):
    def test_source_report_is_recent_and_bound_to_both_inputs(self):
        fetched = {"workbook_sha256": "book", "source_anchors_sha256": "anchors",
                   "checked_at": "2026-12-15"}
        self.assertTrue(current_source_report(fetched, "book", "anchors", date(2026, 12, 22)))
        self.assertFalse(current_source_report(fetched, "book", "anchors", date(2026, 12, 23)))
        self.assertFalse(current_source_report(fetched, "book", "wrong", date(2026, 12, 15)))
        self.assertFalse(current_source_report(fetched, "wrong", "anchors", date(2026, 12, 15)))

    def test_manual_review_is_bound_to_document_workbook_scope_and_date(self):
        url = "https://vgu.edu.vn/scanned-decision"
        source = {"state": "manual_pdf", "http_status": 200, "sha256": "document"}
        check = {"group_id": "cse_001", "locator": "Art. 3", "finding": "Minimum is 50."}
        review = {"url": url, "audit_sha256": "document", "reviewer": "Data maintainer",
                  "review_method": "Visual PDF inspection", "checks": [check],
                  "verified_on": "2026-12-15", "expires_on": "2026-12-22"}
        def accept(record=review, fetched=source, workbook="workbook", groups=None, day=15):
            return accepted_manual_sources(
                {"workbook_sha256": "workbook", "reviews": [record]}, workbook,
                {url: groups or {"cse_001"}}, {url: fetched}, date(2026, 12, day))
        self.assertEqual(accept(), {url})
        self.assertFalse(accept(workbook="changed"))
        self.assertFalse(accept(groups={"cse_001", "cse_002"}))
        self.assertFalse(accept(day=23))
        self.assertFalse(accept(day=14))
        self.assertFalse(accept(fetched=dict(source, sha256="different")))
        self.assertFalse(accept(fetched=dict(source, changed=True)))
        self.assertFalse(accept(fetched=dict(source, http_status=404)))
        self.assertFalse(accept(record=dict(review, checks=[dict(check, finding="")])))

    def test_gate_c_non_critical_url_failures_and_unanchored_scoring(self):
        crit_url = "https://vgu.edu.vn/en/critical"
        non_crit_url = "https://library.vgu.edu.vn/faq/"
        base_report = {
            "sources": [
                {"url": crit_url, "http_status": 200, "state": "accessible", "changed": False, "checked_anchors": ["anchor"]},
                {"url": non_crit_url, "http_status": 200, "state": "accessible", "changed": False, "checked_anchors": ["faq"]},
            ]
        }
        ok_status = source_monitoring_status(
            base_report, {crit_url, non_crit_url}, {crit_url}, set(), source_current=True
        )
        self.assertTrue(ok_status["sources_ok"])
        self.assertEqual(ok_status["score"], 5.0)

        # Unanchored non-critical URL reduces score but does not fail sources_ok if 200 & unchanged
        unanchored_report = {
            "sources": [
                {"url": crit_url, "http_status": 200, "state": "accessible", "changed": False, "checked_anchors": ["anchor"]},
                {"url": non_crit_url, "http_status": 200, "state": "accessible", "changed": False, "checked_anchors": []},
            ]
        }
        unanchored_status = source_monitoring_status(
            unanchored_report, {crit_url, non_crit_url}, {crit_url}, set(), source_current=True
        )
        self.assertTrue(unanchored_status["sources_ok"])
        self.assertEqual(unanchored_status["unanchored_accessible_urls"], [non_crit_url])
        self.assertLess(unanchored_status["score"], 5.0)

        # Non-critical URL failures must fail sources_ok (Gate C)
        for bad_patch in (
            {"http_status": 404},
            {"changed": True},
            {"state": "missing"},
            {"state": "unexpected_destination"},
            {"state": "locator_unmatched"},
        ):
            with self.subTest(bad_patch=bad_patch):
                bad_non_crit = {"url": non_crit_url, "http_status": 200, "state": "accessible", "changed": False, "checked_anchors": ["faq"]}
                bad_non_crit.update(bad_patch)
                status = source_monitoring_status(
                    {"sources": [base_report["sources"][0], bad_non_crit]},
                    {crit_url, non_crit_url},
                    {crit_url},
                    set(),
                    source_current=True,
                )
                self.assertFalse(status["sources_ok"])
                self.assertEqual(status["failed_source_urls"], [non_crit_url])

    def test_expiring_manual_checks_within_7d(self):
        today = date(2026, 12, 23)
        entries = {
            "reviews": [
                {"url": "https://vgu.edu.vn/expired.pdf", "expires_on": "2026-12-22"},
                {"url": "https://vgu.edu.vn/due-today.pdf", "expires_on": "2026-12-23"},
                {"url": "https://vgu.edu.vn/due-in-7d.pdf", "expires_on": "2026-12-30"},
                {"url": "https://vgu.edu.vn/due-later.pdf", "expires_on": "2026-12-31"},
            ]
        }
        warnings = expiring_manual_checks(entries, today=today, within_days=7)
        self.assertEqual(
            warnings,
            [
                {"url": "https://vgu.edu.vn/due-today.pdf", "expires_on": "2026-12-23", "days_remaining": 0},
                {"url": "https://vgu.edu.vn/due-in-7d.pdf", "expires_on": "2026-12-30", "days_remaining": 7},
            ],
        )

    def test_classify_pdf_handles_none_extract_text_page(self):
        null_page = MagicMock()
        null_page.extract_text.return_value = None
        text_page = MagicMock()
        text_page.extract_text.return_value = "Article 12. Taking Effect\napplies to Intake 2021 onwards"
        reader = MagicMock()
        reader.pages = [null_page, text_page]

        with patch("audit_sources.shutil.which", return_value=None), patch(
            "pypdf.PdfReader", return_value=reader
        ):
            state, digest = audit_sources.classify(
                b"%PDF-1.4\n%",
                "application/pdf",
                200,
                "https://vgu.edu.vn/doc.pdf",
                expected=("Article 12. Taking Effect", "applies to Intake 2021 onwards"),
            )
            self.assertEqual(state, "accessible")
            self.assertIsInstance(digest, str)

            unmatched_state, _ = audit_sources.classify(
                b"%PDF-1.4\n%",
                "application/pdf",
                200,
                "https://vgu.edu.vn/doc.pdf",
                expected=("Missing anchor",),
            )
            self.assertEqual(unmatched_state, "locator_unmatched")
