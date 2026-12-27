"""Regression tests for numerical and scope failures found during the audit."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from quality import contains_decimal, contains_integer, quality_issues, scoped_claim_issues
from check_release import source_review_coverage
from validate import read_corpus


class ClaimIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus, cls.groups = read_corpus()

    def test_known_mutations(self):
        for number, correct, wrong in [
            (45, "40%", "90%"),
            (45, "40% of your Core score plus 60%", "60% of your Core score plus 40%"),
            (46, "50 in each part", "49 in each part"),
            (46, "at least 15 out of 30", "more than 15 out of 30"),
            (46, "and graduates of international high-school programs", ""),
            (57, "43,700,000", "99,700,000"),
            (58, "65,550,000", "45,550,000"),
            (60, "87,400,000", "87,000,000"),
            (67, "better than", "at least"),
            (98, "3,000 per kWh", "4,000 per kWh"),
            (98, "two months' rent", "three months' rent"),
            (119, "online form", "paper form at Room 218"),
            (120, "5–7 working days", "five calendar days"),
            (125, "150", "200"),
            (129, "three days", "ten days"),
            (147, "governed academic year 2025–2026", "governs academic year 2026–2027"),
            (157, "42,600,000", "43,700,000"),
            (158, "before August 31", "on or before August 31"),
            (124, "at least 120 CP", "more than 120 CP"),
            (129, "if the Examination Board accepts the reason", "as soon as you provide a reason"),
            (166, "when the eligibility conditions are met", "regardless of eligibility"),
            (167, "before the deadline", "after the deadline"),
            (175, "22 points in 2023", "20 points in 2023"),
            (175, "22 points in 2024", "21 points in 2024"),
            (175, "TestAS 90 and 21", "TestAS 90 and 20"),
            (176, "M5 20 and M2 8.04", "M5 19 and M2 7.85"),
            (188, "30 working days", "30 calendar days"),
        ]:
            with self.subTest(group=number):
                rows = deepcopy(self.corpus)
                rid = next(r for r in rows if r.startswith(f"cse_{number:03}_") and r.endswith("_en"))
                self.assertIn(correct, rows[rid]["answer"])
                rows[rid]["answer"] = rows[rid]["answer"].replace(correct, wrong)
                self.assertIn(rid, scoped_claim_issues(rows)["claim_answer_mismatch"])

    def test_missing_structured_claim_in_one_translation(self):
        rows = deepcopy(self.corpus)
        rid = "cse_045_testas_weight_en"
        claims = json.loads(rows[rid]["claim_evidence"])
        rows[rid]["claim_evidence"] = json.dumps(claims[1:])
        self.assertIn("cse_045_testas_weight", quality_issues(rows, self.groups)["translation_claims"])

    def test_review_ledger_detects_dropped_claim_across_all_translations(self):
        gid = "cse_045_testas_weight"
        groups = {gid: deepcopy(self.groups[gid])}
        first_row = groups[gid][0]
        claims = json.loads(first_row["claim_evidence"])
        ledger = {"workbook_sha256": "example", "groups": [{
            "group_id": gid,
            "source_checked_at": first_row["source_checked_at"],
            "source_urls": [first_row["source"]],
            "confirmed_claim_ids": [claim["claim_id"] for claim in claims],
        }]}
        self.assertEqual(source_review_coverage(ledger, groups, "example")["structured_groups"], 1)
        for row in groups[gid]:
            row["claim_evidence"] = json.dumps(json.loads(row["claim_evidence"])[1:])
        self.assertEqual(source_review_coverage(ledger, groups, "example")["inconsistent_groups"], [gid])
        self.assertFalse(source_review_coverage(ledger, groups, "stale")["ledger_matches_workbook"])

    def test_multilingual_currency_formatting_and_boundaries(self):
        for display in ["43,700,000 VND", "43.700.000 đồng", "43 700 000 VND"]:
            self.assertTrue(contains_integer(display, 43700000))
        self.assertFalse(contains_integer("143,700,000 VND", 43700000))
        self.assertFalse(contains_integer("3.5 days", 3))

    def test_decimal_claim_anchors_accept_both_locales(self):
        self.assertTrue(contains_decimal("mindestens IELTS 6,0", 6.0))
        self.assertTrue(contains_decimal("IELTS 6.00", 6.0))
        self.assertFalse(contains_decimal("16.0", 6.0))
        self.assertFalse(contains_decimal("6.01", 6.0))

    def test_claim_value_cannot_match_an_unrelated_number(self):
        rows = deepcopy(self.corpus)
        rid = "cse_061_full_program_en"
        claims = json.loads(rows[rid]["claim_evidence"])
        estimate = next(claim for claim in claims if claim["claim_id"] == "cse_domestic_eight_semesters")
        estimate["value"] = 43700000
        rows[rid]["claim_evidence"] = json.dumps(claims)
        self.assertIn(rid, scoped_claim_issues(rows)["claim_numeric_mismatch"])

    def test_single_year_in_two_cohort_comparison(self):
        rows = deepcopy(self.corpus)
        rid = "cse_157_tuition_2025_en"
        rows[rid]["year"] = 2025
        self.assertIn(rid, quality_issues(rows, self.groups)["misleading_multi_year"])

    def test_unsupported_official_currency_exception(self):
        rows = deepcopy(self.corpus)
        rid = "cse_058_international_en"
        rows[rid]["answer"] = rows[rid]["answer"].replace(
            "Students on exchange from a German partner university also qualify for the Vietnamese rate. ", ""
        )
        self.assertIn(rid, scoped_claim_issues(rows)["claim_answer_mismatch"])

    def test_domain_claim_mutations_across_five_categories(self):
        cases = [
            (
                "foundation_year",
                "cse_039_completion_credits_en",
                {
                    "claim_id": "fy_completion_credits_80pct",
                    "claim": "Completion requires 80% of internal Foundation Year credits",
                    "answer_anchor": "at least 80% of the available internal Foundation Year credit points",
                    "value": 80,
                    "unit": "%",
                },
                "80%",
                "70%",
            ),
            (
                "english_requirement",
                "cse_051_ielts_entry_en",
                {
                    "claim_id": "entry_ielts_min_5_0",
                    "claim": "Entrance English requirement allows IELTS Academic 5.0",
                    "answer_anchor": "IELTS Academic score of at least 5.0",
                    "value": 5.0,
                    "unit": "IELTS",
                },
                "5.0",
                "6.0",
            ),
            (
                "english_requirement",
                "cse_052_etest_score_en",
                {
                    "claim_id": "entry_etest_min_75",
                    "claim": "Entrance English requirement requires 75 out of 100 on ETEST",
                    "answer_anchor": "at least 75 out of 100 on ETEST",
                    "value": 75,
                    "unit": "points",
                },
                "75 out of 100",
                "80 out of 100",
            ),
            (
                "scholarship",
                "cse_064_full_coverage_en",
                {
                    "claim_id": "full_merit_100_tuition",
                    "claim": "Full Merit 2026 covers 100% of tuition",
                    "answer_anchor": "covers 100% of tuition",
                    "value": 100,
                    "unit": "%",
                },
                "100%",
                "50%",
            ),
            (
                "degree",
                "cse_075_award_title_en",
                {
                    "claim_id": "cse_degree_title_bsc",
                    "claim": "Award title is Bachelor of Science in Computer Science",
                    "answer_anchor": "Bachelor of Science in Computer Science",
                },
                "Bachelor of Science",
                "Bachelor of Engineering",
            ),
            (
                "internship",
                "cse_086_duration_en",
                None,
                "14-week practical training phase",
                "10-week practical training phase",
            ),
            (
                "degree",
                "cse_152_graduation_requirements_en",
                None,
                "180 specialization ECTS",
                "120 specialization ECTS",
            ),
            (
                "scholarship",
                "cse_067_renewal_en",
                None,
                "better than 1.70",
                "at least 1.70",
            ),
        ]
        for category, rid, structured_patch, correct, wrong in cases:
            with self.subTest(category=category, rid=rid):
                rows = deepcopy(self.corpus)
                row = rows[rid]
                self.assertEqual(row["category"], category)
                if structured_patch is not None:
                    claims = json.loads(row.get("claim_evidence") or "[]")
                    if not any(isinstance(c, dict) and c.get("claim_id") for c in claims):
                        base = dict(claims[0]) if claims else {
                            "url": row["source"],
                            "locator": row.get("source_locator", "Section 1"),
                        }
                        base.update(structured_patch)
                        row["claim_evidence"] = json.dumps([base])
                baseline = scoped_claim_issues(rows)
                self.assertNotIn(rid, baseline.get("claim_answer_mismatch", []))
                self.assertNotIn(rid, baseline.get("claim_numeric_mismatch", []))
                self.assertIn(correct, row["answer"])
                row["answer"] = row["answer"].replace(correct, wrong)
                mutated = scoped_claim_issues(rows)
                self.assertIn(rid, mutated["claim_answer_mismatch"])

    def test_sat_admission_1150_vs_scholarship_1280_swap(self):
        # Swapping 2026 supplementary M4 SAT admission 1150 with Decision 213 SAT scholarship 1280
        rows_adm = deepcopy(self.corpus)
        rid_adm = "cse_172_m4_sat_2026_thresholds_en"
        self.assertIn("SAT 1150", rows_adm[rid_adm]["answer"])
        rows_adm[rid_adm]["answer"] = rows_adm[rid_adm]["answer"].replace("SAT 1150", "SAT 1280")
        issues_adm = scoped_claim_issues(rows_adm)
        self.assertIn(rid_adm, issues_adm["claim_answer_mismatch"])

        rows_schol = deepcopy(self.corpus)
        rid_schol = "cse_174_m4_sat_scholarship_tiers_en"
        self.assertIn("1280–1360", rows_schol[rid_schol]["answer"])
        rows_schol[rid_schol]["answer"] = rows_schol[rid_schol]["answer"].replace("1280–1360", "1150–1360")
        issues_schol = scoped_claim_issues(rows_schol)
        self.assertIn(rid_schol, issues_schol["claim_answer_mismatch"])

        rows_conflict = deepcopy(self.corpus)
        rid_guide = "cse_176_admissions_cutoffs_m4_guide_en"
        claims = json.loads(rows_conflict[rid_guide]["claim_evidence"])
        for c in claims:
            if c.get("claim_id") == "supplement_2026_m4_sat":
                c["value"] = 1280
        rows_conflict[rid_guide]["claim_evidence"] = json.dumps(claims)
        issues_conflict = quality_issues(rows_conflict, self.groups)
        self.assertIn(rid_guide, issues_conflict["claim_numeric_mismatch"])
        self.assertIn("supplement_2026_m4_sat", issues_conflict["conflicting_claims"])
        self.assertIn("cse_176_admissions_cutoffs_m4_guide", issues_conflict["translation_claims"])

    def test_cross_year_intake_cutoff_swap(self):
        # Swapping 2026 intake year with 2025 or replacing 2023-2024 result with 2026 supp M5 20
        rows_year = deepcopy(self.corpus)
        rid_172 = "cse_172_m4_sat_2026_thresholds_en"
        rows_year[rid_172]["answer"] = rows_year[rid_172]["answer"].replace("2026", "2025")
        issues_year = quality_issues(rows_year, self.groups)
        self.assertIn(rid_172, issues_year["scope_not_in_answer"])
        self.assertIn("cse_172_m4_sat_2026_thresholds", issues_year["cross_language_numeric_drift"])

        rows_hist = deepcopy(self.corpus)
        rid_175 = "cse_175_historical_cutoffs_pre2026_en"
        self.assertIn("The final CSE graduation-exam cutoff was 22 points in 2023 and 22 points in 2024, with separate English requirements", rows_hist[rid_175]["answer"])
        rows_hist[rid_175]["answer"] = rows_hist[rid_175]["answer"].replace(
            "The final CSE graduation-exam cutoff was 22 points in 2023 and 22 points in 2024, with separate English requirements",
            "published as M5 20 for 2023–2025",
        )
        self.assertIn(rid_175, scoped_claim_issues(rows_hist)["claim_answer_mismatch"])

        rows_intake = deepcopy(self.corpus)
        rid_176 = "cse_176_admissions_cutoffs_m4_guide_en"
        claims = json.loads(rows_intake[rid_176]["claim_evidence"])
        for c in claims:
            if c.get("claim_id") == "supplement_2026_m5_threshold":
                c["intake"] = 2025
        rows_intake[rid_176]["claim_evidence"] = json.dumps(claims)
        self.assertIn("cse_176_admissions_cutoffs_m4_guide", quality_issues(rows_intake, self.groups)["translation_claims"])

    def test_p0_p2_and_fy_claim_mutations(self):
        # FY course code, subject emphasis, and scope anchor mutations across cse_182..185 & cse_059
        fy_mutations = [
            ("cse_182_fy_academic_writing_2_en", "60EAP004", "60EAP001"),
            ("cse_182_fy_academic_writing_2_en", "referencing and citation techniques", "oral presentation techniques"),
            ("cse_183_fy_intro_programming_en", "Python", "Ruby"),
            ("cse_183_fy_intro_programming_en", "60SCI025", "60SCI099"),
            ("cse_184_fy_exploring_cs_en", "computer networks, and artificial intelligence", "quantum hardware and biology"),
            ("cse_184_fy_exploring_cs_en", "60SCI026", "60SCI099"),
            ("cse_185_fy_applied_math_en", "60SCI003-Applied Math for Computer Science", "60SCI003-Calculus 1"),
            ("cse_185_fy_applied_math_en", "Engineering Mathematics 2", "Engineering Mathematics 1"),
            ("cse_059_fixed_en", "2025 CSE intake", "2027 CSE intake"),
        ]
        for rid, correct, wrong in fy_mutations:
            with self.subTest(rid=rid, wrong=wrong):
                rows = deepcopy(self.corpus)
                self.assertIn(correct, rows[rid]["answer"])
                rows[rid]["answer"] = rows[rid]["answer"].replace(correct, wrong)
                self.assertIn(rid, scoped_claim_issues(rows)["claim_answer_mismatch"])

        # cse_061_full_program: unit/scope/calculation/operand mutations
        rows_ans = deepcopy(self.corpus)
        rid_61 = "cse_061_full_program_en"
        rows_ans[rid_61]["answer"] = rows_ans[rid_61]["answer"].replace("349,600,000", "340,000,000")
        ans_issues = scoped_claim_issues(rows_ans)
        self.assertIn(rid_61, ans_issues["claim_answer_mismatch"])
        self.assertIn(rid_61, ans_issues["calculation_answer_mismatch"])

        rows_scope = deepcopy(self.corpus)
        rows_scope[rid_61]["answer"] = rows_scope[rid_61]["answer"].replace("2026", "2027")
        scope_issues = quality_issues(rows_scope, self.groups)
        self.assertIn(rid_61, scope_issues["scope_not_in_answer"])
        self.assertIn("cse_061_full_program", scope_issues["cross_language_numeric_drift"])

        rows_calc = deepcopy(self.corpus)
        calc = json.loads(rows_calc[rid_61]["calculation"])
        calc["operands"] = [42600000, 8]
        calc["result"] = 340800000
        rows_calc[rid_61]["calculation"] = json.dumps(calc)
        calc_issues = scoped_claim_issues(rows_calc)
        self.assertIn(rid_61, calc_issues["calculation_operand_mismatch"])
        self.assertIn(rid_61, calc_issues["calculation_answer_mismatch"])
