"""Release source review requires current, pinned and complete evidence."""
from datetime import date
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_release import accepted_manual_sources, current_source_report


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
