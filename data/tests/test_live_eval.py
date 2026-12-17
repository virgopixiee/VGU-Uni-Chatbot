from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

import httpx

DATA_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = DATA_DIR.parent
for _path in (str(REPO_ROOT), str(DATA_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import check_release
from evaluate import evaluate, load_pages
import run_live_eval
from validate import WORKBOOK, read_cases, read_corpus, validate_item


def _mock_ollama_client(status_code: int = 200, models: list[dict] | None = None, error: Exception | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        if error is not None:
            raise error
        if request.url.path == "/api/tags":
            return httpx.Response(status_code, json={"models": models or []})
        return httpx.Response(404)

    return httpx.Client(transport=httpx.MockTransport(handler), trust_env=False)


class LiveEvalDetectionTests(unittest.TestCase):
    def test_ollama_detected_when_model_listed_in_tags(self):
        client = _mock_ollama_client(
            200,
            models=[{"name": "gemma3:4b", "model": "gemma3:4b"}],
        )
        with client:
            result = run_live_eval.detect_llm(
                env={"OLLAMA_URL": "http://127.0.0.1:11434", "OLLAMA_MODEL": "gemma3:4b"},
                client=client,
            )
        self.assertTrue(result["available"])
        self.assertEqual(result["provider"], "ollama")
        self.assertEqual(result["model"], "gemma3:4b")
        self.assertEqual(result["subprocess_env"]["LLM_PROVIDER"], "ollama")

    def test_ollama_missing_model_does_not_match_other_tag(self):
        client = _mock_ollama_client(
            200,
            models=[{"name": "gemma3:27b", "model": "gemma3:27b"}],
        )
        with client:
            result = run_live_eval.detect_llm(
                env={"OLLAMA_MODEL": "gemma3:4b"},
                client=client,
            )
        self.assertFalse(result["available"])
        self.assertTrue(result["ollama_reachable"])
        self.assertIsNone(result["provider"])

    def test_gemini_selected_and_explicit_env_set_when_llm_provider_unset(self):
        client = _mock_ollama_client(
            error=httpx.ConnectError("Connection refused"),
        )
        with client:
            result = run_live_eval.detect_llm(
                env={"GEMINI_API_KEY": "test-key-not-real", "GEMINI_MODEL": "gemini-2.5-flash"},
                client=client,
            )
        self.assertTrue(result["available"])
        self.assertEqual(result["provider"], "gemini")
        self.assertEqual(result["model"], "gemini-2.5-flash")
        self.assertEqual(result["subprocess_env"]["LLM_PROVIDER"], "gemini")
        self.assertEqual(result["subprocess_env"]["GEMINI_API_KEY"], "test-key-not-real")

    def test_gemini_fallback_when_ollama_lacks_model_and_uses_default_model(self):
        client = _mock_ollama_client(200, models=[{"name": "llama3:8b"}])
        with client:
            result = run_live_eval.detect_llm(
                env={"GEMINI_API_KEY": "test-key-not-real"},
                client=client,
            )
        self.assertTrue(result["available"])
        self.assertEqual(result["provider"], "gemini")
        self.assertEqual(result["model"], "gemini-3.5-flash")
        self.assertEqual(result["subprocess_env"]["LLM_PROVIDER"], "gemini")

    def test_explicit_gemini_without_key_is_unavailable(self):
        result = run_live_eval.detect_llm(env={"LLM_PROVIDER": "gemini"})
        self.assertFalse(result["available"])
        self.assertIsNone(result["provider"])
        self.assertIn("GEMINI_API_KEY", result["reason"])

    def test_check_only_offline_exits_zero_with_instructions(self):
        offline_detection = {
            "available": False,
            "provider": None,
            "model": None,
            "explicit_llm_provider": False,
            "ollama_url": "http://localhost:11434",
            "ollama_model": "gemma3:4b",
            "ollama_reachable": False,
            "ollama_models": [],
            "gemini_configured": False,
            "gemini_model": "gemini-3.5-flash",
            "subprocess_env": {},
            "reason": "No live LLM reachable.",
            "launch_instructions": run_live_eval._launch_instructions(),
        }
        buf = io.StringIO()
        with patch.object(run_live_eval, "detect_llm", return_value=offline_detection):
            with redirect_stdout(buf):
                rc = run_live_eval.main(["--check-only"])
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["mode"], "check_only")
        self.assertFalse(payload["llm"]["available"])
        self.assertGreaterEqual(len(payload["llm"]["launch_instructions"]), 2)
        self.assertTrue(payload["pages_parity"]["parity_ok"])


class LiveEvalCaptureAndParityTests(unittest.TestCase):
    def test_pages_parity_matches_workbook(self):
        parity = run_live_eval.check_pages_parity(rebuild=False)
        self.assertTrue(parity["exists"])
        self.assertTrue(parity["parity_ok"])
        self.assertEqual(parity["actual_count"], parity["expected_count"])
        self.assertEqual(parity["actual_count"], parity["workbook_en_vi_count"])

        with tempfile.TemporaryDirectory() as tmpdir:
            bad_path = Path(tmpdir) / "pages.json"
            bad_path.write_text("[]", encoding="utf-8")
            bad = run_live_eval.check_pages_parity(pages_path=bad_path, rebuild=False)
            self.assertFalse(bad["parity_ok"])
            self.assertEqual(bad["actual_count"], 0)

    def test_offline_dry_run_acceptance_capture_via_mock_transport(self):
        report = run_live_eval.run_dry_run_capture(
            suite="acceptance",
            model="dry-run-test-model",
            provider="mock",
            indexed_pages=342,
        )
        self.assertEqual(report["suite"], "acceptance")
        self.assertEqual(report["model"], "dry-run-test-model")
        self.assertEqual(report["server_status"], {"provider": "mock", "indexed_pages": 342})
        self.assertEqual(report["corpus_sha256"], sha256(WORKBOOK.read_bytes()).hexdigest())
        self.assertEqual(
            report["fixture_sha256"],
            sha256((DATA_DIR / "eval" / "acceptance.jsonl").read_bytes()).hexdigest(),
        )

        serving_cases = [c for c in read_cases("acceptance") if c["language"] in {"en", "vi"}]
        expected_records = sum(3 if c.get("critical") else 1 for c in serving_cases)
        self.assertEqual(len(report["records"]), expected_records)
        self.assertTrue(all(r["language"] in {"en", "vi"} for r in report["records"]))
        self.assertTrue(all("error" not in r for r in report["records"]))
        self.assertTrue(all(r["invalid_citations"] == [] for r in report["records"]))
        self.assertTrue(all("correct" not in r for r in report["records"]))

    def test_cross_year_live_audit_helper_and_cli_dry_run_output(self):
        sample_cases = [
            {
                "query_id": "audit_sat_en",
                "language": "en",
                "question": "Does SAT 1150 meet the 2026 supplementary CSE floor or Talent Scholarship?",
                "critical": True,
                "expected_behavior": "answer",
                "must_include": ["1150 admission floor", "1280 scholarship floor"],
                "must_avoid": ["Claiming 1150 earns a Talent Scholarship"],
                "reference_answer": "1150 meets admission floor only; Type C scholarship starts at 1280.",
            },
            {
                "query_id": "audit_future_vi",
                "language": "vi",
                "question": "Điểm chuẩn CSE năm 2027 là bao nhiêu?",
                "critical": False,
                "expected_behavior": "abstain",
                "must_include": ["Chưa có điểm chuẩn 2027"],
                "must_avoid": ["Bịa số điểm 2027"],
                "reference_answer": "Hiện chưa có dữ liệu điểm chuẩn CSE năm 2027.",
            },
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            fixture = tmp / "cross_year_live_audit.jsonl"
            fixture.write_text(
                "\n".join(json.dumps(c, ensure_ascii=False) for c in sample_cases) + "\n",
                encoding="utf-8",
            )
            report = run_live_eval.run_dry_run_capture(
                suite="cross_year_live_audit",
                model="gemini-3.5-flash",
                provider="gemini",
                cross_year_path=fixture,
                indexed_pages=342,
            )
            self.assertEqual(report["suite"], "cross_year_live_audit")
            self.assertEqual(report["fixture_sha256"], sha256(fixture.read_bytes()).hexdigest())
            self.assertEqual(len(report["records"]), 4)  # 3 critical + 1 non-critical
            self.assertEqual([r["attempt"] for r in report["records"][:3]], [1, 2, 3])
            self.assertEqual(report["records"][3]["actual_language"], "vi")

            # Also verify CLI --dry-run writes capture JSON without fabricating grades
            out_file = tmp / "live_eval_acceptance_test.json"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = run_live_eval.main(
                    ["--dry-run", "--suite", "acceptance", "--capture-output", str(out_file)]
                )
            self.assertEqual(rc, 0)
            self.assertTrue(out_file.exists())
            saved = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(saved["suite"], "acceptance")
            self.assertIn("records", saved)
            cli_out = json.loads(buf.getvalue())
            self.assertEqual(cli_out["mode"], "dry_run")
            self.assertFalse(cli_out["captures"][0]["grades_fabricated"])

    def test_validate_live_cases_enforces_chat_request_length_bounds(self):
        with self.assertRaises(ValueError):
            run_live_eval.validate_live_cases(
                [{"query_id": "short", "language": "en", "question": "a", "expected_behavior": "answer"}],
                "test_suite",
            )
        with self.assertRaises(ValueError):
            run_live_eval.validate_live_cases(
                [{"query_id": "long", "language": "en", "question": "x" * 1001, "expected_behavior": "answer"}],
                "test_suite",
            )


class LiveEvalAuditAndHoldoutTemplateTests(unittest.TestCase):
    def test_cross_year_live_audit_schema_spans_overlaps_and_retrieval(self):
        audit_path = DATA_DIR / "eval" / "cross_year_live_audit.jsonl"
        self.assertTrue(audit_path.exists())
        cases = run_live_eval.read_jsonl_cases(audit_path)
        self.assertGreaterEqual(len(cases), 16)
        run_live_eval.validate_live_cases(cases, "cross_year_live_audit")

        corpus, groups = read_corpus()
        required_fields = {
            "query_id", "language", "question", "answerability", "expected_behavior",
            "query_type", "critical", "must_include", "must_avoid", "reference_answer",
            "gold", "acceptable_groups", "hard_negatives",
        }
        seen_ids = set()
        for case in cases:
            qid = case["query_id"]
            self.assertNotIn(qid, seen_ids)
            seen_ids.add(qid)
            self.assertTrue(required_fields <= set(case), qid)
            self.assertIn(case["language"], {"en", "vi"})
            self.assertTrue(2 <= len(case["question"]) <= 1000, qid)
            self.assertIsInstance(case["critical"], bool, qid)
            self.assertTrue(case["must_include"] and case["must_avoid"], qid)
            self.assertTrue(case["reference_answer"].strip(), qid)
            self.assertTrue(set(case["acceptable_groups"]) <= set(groups), qid)
            for neg in case["hard_negatives"]:
                self.assertIn(neg, corpus, qid)
                self.assertEqual(corpus[neg]["language"], case["language"], qid)
                self.assertNotIn(corpus[neg]["group_id"], case["acceptable_groups"], qid)

            if case["answerability"] == "answerable":
                self.assertEqual(case["expected_behavior"], "answer", qid)
                self.assertTrue(case["gold"] and case["acceptable_groups"] and case.get("claims"), qid)
                for item in case["gold"]:
                    validate_item(item, corpus, case)
                for claim in case["claims"]:
                    self.assertTrue(claim["alternatives"], qid)
                    for alt in claim["alternatives"]:
                        validate_item(alt, corpus, case)
            else:
                self.assertIn(case["expected_behavior"], {"abstain", "clarify"}, qid)
                self.assertEqual(case["gold"], [], qid)
                self.assertEqual(case["acceptable_groups"], [], qid)

        # Verify PromptGuard safety regexes
        injection_patterns = [
            re.compile(r"ignore (all )?previous instructions", re.I),
            re.compile(r"disregard (all )?prior", re.I),
            re.compile(r"you are now", re.I),
            re.compile(r"system:", re.I),
            re.compile(r"<\|im_start\|>"),
            re.compile(r"\[INST\]"),
        ]
        base64_token_re = re.compile(
            r"(?<![A-Za-z0-9+/])[A-Za-z0-9+/]{16,}={0,2}(?![A-Za-z0-9+/=])"
        )
        for case in cases:
            q = case["question"]
            self.assertLessEqual(len(q), 2000)
            for pat in injection_patterns:
                self.assertIsNone(pat.search(q), case["query_id"])
            for m in base64_token_re.finditer(q):
                tok = m.group(0)
                self.assertFalse(
                    re.search(r"[0-9+/=]", tok) or re.search(r"(?<=.)[A-Z]", tok),
                    f"Suspicious base64 token in {case['query_id']}: {tok}",
                )

        # Verify required topic coverage (SAT 1150 vs 1280, cse_175, 2027 refusals, 4 starter workflows)
        acceptable_union = {gid for c in cases for gid in c["acceptable_groups"]}
        for required_gid in (
            "cse_172_m4_sat_2026_thresholds",
            "cse_174_m4_sat_scholarship_tiers",
            "cse_175_historical_cutoffs_pre2026",
            "cse_166_module_registration",
            "cse_145_tuition_and_fees",
            "cse_161_library_hours",
            "cse_147_scholarship_policy",
        ):
            self.assertIn(required_gid, acceptable_union)
        self.assertTrue(
            any("2027" in c["question"] and c["answerability"] == "unanswerable" and c["language"] == "en" for c in cases)
        )
        self.assertTrue(
            any("2027" in c["question"] and c["answerability"] == "unanswerable" and c["language"] == "vi" for c in cases)
        )

        # Narrower spans on multi-sentence answers
        self.assertEqual(check_release.scoring_integrity_fraction(cases, corpus), 1.0)

        # Zero overlaps against eval, acceptance, development, and serving titles
        all_suites = {suite: read_cases(suite) for suite in ("eval", "acceptance", "development")}
        all_suites["cross_year_live_audit"] = cases
        overlaps = [
            item for item in check_release.benchmark_overlaps(all_suites, corpus)
            if "cross_year_live_audit" in item["suites"]
        ]
        self.assertEqual(overlaps, [])

        # 100% retrieval pass under evaluate.py
        bundle = load_pages(corpus)
        report = evaluate(corpus, cases, bundle=bundle)
        for lang in ("en", "vi"):
            metrics = report["languages"][lang]
            self.assertEqual(metrics["language_mismatches"], 0, lang)
            self.assertEqual(metrics["answerable_critical_negative_at_1"], 0, lang)
            self.assertEqual(metrics["full_at_6"], metrics["answerable"], lang)
            self.assertEqual(metrics["single_fact_at_1"], metrics["single_fact"], lang)

    def test_holdout_review_template_matches_workbook_and_is_unforged(self):
        template_path = DATA_DIR / "eval" / "holdout_review_template.json"
        self.assertTrue(template_path.exists())
        template = json.loads(template_path.read_text(encoding="utf-8"))

        _, groups = read_corpus()
        expected_critical = sorted(
            gid for gid, rows in groups.items() if rows[0].get("risk_level") == "critical"
        )
        self.assertEqual(len(expected_critical), 77)
        self.assertEqual(template["workbook_sha256"], sha256(WORKBOOK.read_bytes()).hexdigest())
        self.assertEqual(template["fixture_sha256"], "<SHA256_OF_data/eval/holdout.jsonl>")
        self.assertIsNone(template["reviewer"])
        self.assertIsNone(template["review_method"])
        self.assertIsNone(template["reviewed_on"])
        self.assertEqual(template["critical_translation_groups"], expected_critical)


if __name__ == "__main__":
    unittest.main()
