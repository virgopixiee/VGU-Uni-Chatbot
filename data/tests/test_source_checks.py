"""Release source review requires current, pinned and complete evidence."""
from datetime import date
import json
from pathlib import Path
import sys
import tempfile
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
from validate import DATA, binary_sha256, canonical_text_sha256, read_corpus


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

    def test_canonical_text_sha256_normalizes_crlf_while_binary_differs(self):
        with tempfile.TemporaryDirectory() as tmp:
            lf_path = Path(tmp) / "lf.json"
            crlf_path = Path(tmp) / "crlf.json"
            lf_path.write_bytes(b'{\n  "key": "value"\n}\n')
            crlf_path.write_bytes(b'{\r\n  "key": "value"\r\n}\r\n')
            self.assertEqual(canonical_text_sha256(lf_path), canonical_text_sha256(crlf_path))
            self.assertNotEqual(binary_sha256(lf_path), binary_sha256(crlf_path))

    def test_evaluate_claim_state_expiry_hash_mismatch_alt_source_and_cascade(self):
        corpus, groups = read_corpus()
        manual_records = json.loads((DATA / "eval" / "reports" / "manual_source_checks.json").read_text(encoding="utf-8"))
        pinned_wb_hash = manual_records["workbook_sha256"]

        # Deterministic offline source_report matching manual_source_checks.json (immune to live HTTP 502s)
        manual_by_url = {rec["url"]: rec for rec in manual_records["reviews"]}
        all_urls = {
            row[field]
            for row in corpus.values()
            for field in ("source", "secondary_source")
            if row.get(field)
        } | {
            c["url"]
            for row in corpus.values()
            for c in json.loads(row.get("claim_evidence") or "[]")
            if isinstance(c, dict) and c.get("url")
        }
        source_rows = []
        for url in sorted(all_urls):
            if url in manual_by_url:
                rec = manual_by_url[url]
                source_rows.append({
                    "url": url,
                    "state": "manual_pdf" if ".pdf" in url.lower() else "manual_render",
                    "http_status": 200,
                    "sha256": rec["audit_sha256"],
                    "changed": False,
                })
            else:
                source_rows.append({
                    "url": url,
                    "state": "accessible",
                    "http_status": 200,
                    "sha256": "synthetic-sha256",
                    "changed": False,
                    "checked_anchors": ["anchor"],
                })
        source_report = {"checked_at": "2026-12-18", "sources": source_rows}

        # On 2026-12-30: 2026-12-29 reviews expire, while 2026-12-30 reviews (e.g., cse_domestic_2026) remain supported
        dec30 = {
            r["claim_key"]: r
            for r in audit_sources.evaluate_claim_state(
                corpus, groups, source_report, manual_records,
                today=date(2026, 12, 30), workbook_sha256=pinned_wb_hash,
            )
        }
        self.assertTrue(
            any("manual_check_expired:2026-12-29" in r["blocking_reasons"] for r in dec30.values())
        )
        self.assertEqual(dec30["cse_domestic_2026"]["resolution"], "supported")
        self.assertEqual(dec30["cse_domestic_two_semesters"]["resolution"], "supported")
        self.assertEqual(dec30["cse_domestic_eight_semesters"]["resolution"], "supported")

        # On 2026-12-31: 2026-12-30 manual check expires and cascades block to derived claims
        dec31 = {
            r["claim_key"]: r
            for r in audit_sources.evaluate_claim_state(
                corpus, groups, source_report, manual_records,
                today=date(2026, 12, 31), workbook_sha256=pinned_wb_hash,
            )
        }
        self.assertEqual(dec31["cse_domestic_2026"]["resolution"], "unavailable")
        self.assertEqual(dec31["cse_domestic_2026"]["blocking_reasons"], ["manual_check_expired:2026-12-30"])
        for derived_key in ("cse_domestic_two_semesters", "cse_domestic_eight_semesters"):
            self.assertEqual(dec31[derived_key]["resolution"], "unavailable")
            self.assertIn("base_claim_blocked:cse_domestic_2026", dec31[derived_key]["blocking_reasons"])

        # Workbook hash mismatch blocks manual-only claims and cascades to derived claims
        mismatch = {
            r["claim_key"]: r
            for r in audit_sources.evaluate_claim_state(
                corpus, groups, source_report, manual_records,
                today=date(2026, 12, 18), workbook_sha256="stale-workbook-hash",
            )
        }
        self.assertEqual(mismatch["cse_domestic_2026"]["resolution"], "unavailable")
        self.assertIn("manual_check_workbook_hash_mismatch", mismatch["cse_domestic_2026"]["blocking_reasons"])
        self.assertEqual(mismatch["cse_domestic_two_semesters"]["resolution"], "unavailable")
        self.assertIn("base_claim_blocked:cse_domestic_2026", mismatch["cse_domestic_two_semesters"]["blocking_reasons"])

        # Alternative exact accessible anchored source takes precedence over expired manual check
        alt_url = "https://vgu.edu.vn/en/accessible-alt"
        pdf_url = "https://vgu.edu.vn/manual-only.pdf"
        syn_claims = [{
            "claim_id": "alt_claim",
            "claim": "Sample fee is 43,700,000 VND",
            "answer_anchor": "43,700,000 VND",
            "value": 43700000,
            "unit": "VND",
            "url": pdf_url,
            "locator": "Page 1",
        }]
        syn_corpus = {}
        syn_rows = []
        for lang in ("en", "vi", "de"):
            rid = f"cse_998_alt_{lang}"
            row = {
                "id": rid, "category": "tuition", "language": lang,
                "question": f"Q ({lang})?", "answer": "Tuition is 43,700,000 VND per semester in 2026.",
                "source": pdf_url, "secondary_source": alt_url, "year": "2026", "note": "",
                "group_id": "cse_998_alt", "record_type": "kb_faq", "verification_status": "VERIFIED",
                "status": "verified", "review_due": "2027-06-14", "source_locator": "Page 1",
                "applicable_scope": "2026 intake", "risk_level": "critical",
                "claim_evidence": json.dumps(syn_claims), "calculation": "",
            }
            syn_corpus[rid] = row
            syn_rows.append(row)
        syn_report = {
            "checked_at": "2026-12-18",
            "sources": [
                {"url": pdf_url, "state": "manual_pdf", "http_status": 200, "sha256": "pdfsha", "changed": False},
                {"url": alt_url, "state": "accessible", "http_status": 200, "sha256": "altsha", "changed": False,
                 "checked_anchors": ["43,700,000 VND per semester"]},
            ],
        }
        syn_manual = {
            "workbook_sha256": "wb",
            "reviews": [{
                "url": pdf_url, "audit_sha256": "pdfsha", "verified_on": "2026-12-01", "expires_on": "2026-12-15",
                "checks": [{"group_id": "cse_998_alt", "locator": "Page 1", "finding": "43.7m"}],
            }],
        }
        syn_res = audit_sources.evaluate_claim_state(
            syn_corpus, {"cse_998_alt": syn_rows}, syn_report, syn_manual,
            today=date(2026, 12, 18), workbook_sha256="wb",
        )
        self.assertEqual(len(syn_res), 1)
        self.assertEqual(syn_res[0]["resolution"], "supported")
        self.assertEqual(syn_res[0]["evidence_type"], "accessible")
        self.assertEqual(syn_res[0]["url"], alt_url)
        self.assertEqual(syn_res[0]["blocking_reasons"], [])

    def test_alt_source_rejects_unrelated_or_partial_anchors(self):
        corpus, groups = read_corpus()
        alt_url = "https://vgu.edu.vn/en/unrelated-alt"

        # 1. Bare number without unit/subject context ("Học bổng DAAD loại 2" vs value=2, unit="years")
        sr_bare_num = {
            "url": alt_url, "state": "accessible", "http_status": 200,
            "sha256": "alt1", "changed": False, "checked_anchors": ["Học bổng DAAD loại 2"],
        }
        claim_2yr = {
            "claim_id": "merit_213_m4_2yr_validity",
            "claim": "Method 4 certificates must be issued within 2 years",
            "answer_anchor": "within 2 years up to the application date",
            "value": 2,
            "unit": "years",
        }
        self.assertFalse(
            audit_sources._alt_source_establishes_claim(sr_bare_num, [claim_2yr], corpus["cse_174_m4_sat_scholarship_tiers_en"])
        )

        # 2. Single-claim non-numeric groups (cse_032_separate_degree, cse_088_paid) reject unrelated "DAAD scholarship"
        sr_daad = {
            "url": alt_url, "state": "accessible", "http_status": 200,
            "sha256": "alt2", "changed": False, "checked_anchors": ["DAAD scholarship"],
        }
        for rid in ("cse_032_separate_degree_en", "cse_088_paid_en"):
            with self.subTest(rid=rid):
                row = corpus[rid]
                occ_claims = json.loads(row["claim_evidence"])
                self.assertFalse(audit_sources._alt_source_establishes_claim(sr_daad, occ_claims, row))

                # End-to-end evaluate_claim_state must NOT rescue when primary URL fails
                gid = row["group_id"]
                syn_corpus = {r["id"]: dict(r, secondary_source=alt_url) for r in groups[gid]}
                syn_groups = {gid: [syn_corpus[r["id"]] for r in groups[gid]]}
                primary_url = row["source"]
                syn_report = {
                    "checked_at": "2026-12-18",
                    "sources": [
                        {"url": primary_url, "state": "unavailable", "http_status": 502, "changed": False},
                        sr_daad,
                    ],
                }
                res = audit_sources.evaluate_claim_state(
                    syn_corpus, syn_groups, syn_report, {"workbook_sha256": "wb", "reviews": []},
                    today=date(2026, 12, 18), workbook_sha256="wb",
                )
                self.assertEqual(len(res), 1)
                self.assertEqual(res[0]["resolution"], "unavailable")
                self.assertNotEqual(res[0]["url"], alt_url)

        # 3. Partial SAT anchor "1280 - 1360" without "1361"/"1450"/"SAT" does NOT rescue merit_213_m4_sat_tiers
        sr_partial_sat = {
            "url": alt_url, "state": "accessible", "http_status": 200,
            "sha256": "alt3", "changed": False, "checked_anchors": ["1280 - 1360"],
        }
        sat_row = corpus["cse_174_m4_sat_scholarship_tiers_en"]
        sat_claim = next(
            c for c in json.loads(sat_row["claim_evidence"])
            if c["claim_id"] == "merit_213_m4_sat_tiers"
        )
        self.assertFalse(audit_sources._alt_source_establishes_claim(sr_partial_sat, [sat_claim], sat_row))
