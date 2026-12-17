# Data change log

## December 16, 2026 — Phases A–F production dataset release preparation

- **Phase A (Source Audit & Manual Check Reduction):** Fixed `None`-page `extract_text()` handling in `data/audit_sources.py` so multi-page PDFs with scanned/blank pages never raise `TypeError`. Promoted 5 extractable PDFs (Decisions `20` and `40`, both CSE Module Handbooks, and Dormitory 2024–25 `#page=4`) and anchored `hocbong`, the `09/07/2026` `điểm sàn` post, and `CSE, SPE, AIP.pdf` in `data/eval/source_anchors.json`, reaching **29 anchored `accessible` URLs** (`0` `locator_unmatched`, `50` URLs monitored). Reduced `data/eval/reports/manual_source_checks.json` from **16 to 14** entries (**15 to 13 critical**) and generated `data/eval/reports/manual_source_renewal_checklist.md` ahead of the `2026-12-29`/`2026-12-30` expiry window.
- **Phase B & C (Primary-Source Verification & 10 New Trilingual Groups):** Visually verified `07/TB-ĐHVĐ`, signed `Decision 213/QĐ-ĐHVĐ`, the `09/07/2026` `điểm sàn` notice, `Decisions 20` & `40`, and `Dormitory 2024–25`. Appended **10 trilingual groups (`cse_172`–`cse_181`, 30 rows)** to `data/curated/knowledge_base_v4.xlsx`, bringing the corpus to **543 rows / 181 groups** (`77` critical groups, **362 EN+VI served pages**, `0` skipped, `181/181` structured `claim_evidence` and `source_review.json` coverage). Closed 4 workflows in `data/eval/reports/coverage.json` (leaving 2 outstanding) and updated `data/README.md`.
- **Phase D (Benchmark & Unit/Mutation Test Expansion):** Expanded `development.jsonl` (`1585 -> 1683`), `acceptance.jsonl` (`72 -> 81`), and `eval.jsonl` (`65 -> 77`) with critical boundary, cross-year SAT/cutoff, and adjacent-2027 unanswerable cases while keeping `data/eval/holdout_internal_v2.jsonl` untouched (`git diff` empty), `0%` whole-answer multi-sentence spans, and `benchmark_overlaps == []`. Expanded `data/tests/` from **28 to 44 tests** across `test_claims.py` (`11`, adding SAT `1150`/`1280` and cross-year cutoff swap mutations), `test_quality.py` (`16`, updating `acceptance` assertions and adding PromptGuard/length/Base64 regex checks), `test_source_checks.py` (`5`, adding `None`-page PDF extraction test), and `test_live_eval.py` (`12`).
- **Phase E (Title-Only Retrieval & Stability Alignment):** Applied `32` surgical title-only (`question`) edits on existing rows with **zero edits to existing `answer` bodies** (`cse_001`–`cse_171`). Drove German `acceptance` `full@6` to **20/20 (100.0%)** and `single_fact@1` to **14/14 (100.0%)**, reduced DE 20-seed permutation drift from `0.021459` to **0.000000**, eliminated all `critical_order_sensitive_cases` (`14 -> 0`, `[]`), achieved `retrieval_targets_met == True` for `de`, `en`, and `vi`, maintained `answerable_critical_negative_at_1 == 0` and all 4 Streamlit starter prompts (`cse_147` at `#1`), and raised `rubric_evidence_score` from **73.0 to 76.0** (`stability: 0.0 -> 3.0`). Documented before/after metrics in `data/eval/reports/backend_retrieval_ceiling.md`.
- **Phase F (Gate F Runner & Gate G Kit):** Added `data/run_live_eval.py` (auto-detecting Ollama/Gemini, verifying `pages.json` parity, supporting `--check-only`, `--dry-run`, `--capture-output`, `--suite`, `--url`), `data/eval/cross_year_live_audit.jsonl` (`18` live-audit cases), `data/eval/holdout_authoring_guide.md`, `data/eval/holdout_review_template.json`, `data/tests/test_live_eval.py` (`12` offline mocked-HTTP & schema tests), and `data/.gitignore` (`eval/reports/live_eval_*.json`).

## December 16, 2026 (prior overhaul)

- Rechecked 11 examination, internship, thesis and graduation groups against signed Decisions 20 and 40. Scoped the CSE regulation from intake 2021, distinguished regulatory durations from the published program overview, and clarified exam absence, module withdrawal and extension procedures. Added 18 development cases. Numeric checks now require the claimed value in its own evidence span.
- Rechecked 13 tuition and payment groups against Decision 239, its amendment, the Finance country list and VGU's rendered extension instructions. The current workbook distinguishes country-list and German exchange eligibility, includes the semester deadlines, and reflects the online extension form and 5–7 working-day response window. The review ledger maps each revised claim to a provision or passage.
- Reviewed the signed Merit and dormitory decisions. Clarified the end of Decision 53's applicability, retained the historical 2025–2026 tiers, and removed the old fee notice from the current dormitory answer. Added the separately billed utility, management and registration fees from Decision 508.
- Tested five Vietnamese title edits. The candidate recovered 14 development cases. The subsequent release check found three critical Vietnamese holdout misses and flagged one title for benchmark overlap, so the original titles were restored. See the [trial report](eval/reports/vietnamese_title_trial.json).
- Reverified Method 1 Digital TestAS against the 2026 VGU notice. Recorded the individual weights, component floor, English and CSE selection requirements, graduation exam threshold and exemptions in the serving workbook.
- Added six claim-level boundary questions and mutation tests for the previously undetected TestAS errors. All historical questions and gold evidence remain in place.
- The release checker now reconciles the source review ledger with the workbook and reports coverage of fully identified claim entries. Rubric version 2 awards claim provenance credit from that coverage. Scores from the previous rubric are retained as historical results.

## Current policies and frozen benchmark

- Rechecked the last five carried-forward reviews directly against VGU publications, including a visual review of the scanned 2025 fee table. The source ledger documents all 167 groups.
- Updated the scholarship FAQ for the supersession of Decision 53 by Decision 213 in academic year 2026–2027. Added published dormitory rates, the deposit and exclusions from Decision 508. Linked the official country list from both international tuition records and preserved the scope of older amounts.
- Completed the critical boundary benchmark and froze 400 internally authored holdout cases. Added development checks for the new policy material. All historical questions are retained.
- Updated three titles for module registration, Merit scholarships, and German dormitory guidance. Compared the changes through the production ranker against development and regression before authoring them into the workbook.

## Critical source checks and benchmark expansion

- Added PDF extraction and verified specific official HTML and PDF anchors. Recorded ten scoped manual checks of scanned or rendered material, including direct visual inspection of the 2025 tuition and Merit decisions.
- Completed the dedicated development case minimum for all 167 groups and the 50 multi-document and 75 unsupported cases per serving language. Added more critical boundary scenarios with explicit expected outcomes.
- The data release check now passes structure, fact integrity and source freshness. Vietnamese general regression remains at 24/31, and 15 unit and integration tests pass.

## Dedicated benchmark coverage and remaining source review

- Added source review and dates for the final 74 groups lacking structured provenance. Split scholarship citations by claim and included the official programme link in the served answer. Clarified that late-enrolment support is referral guidance.
- Added dedicated development questions for every group in English, Vietnamese and German, plus new multi-document, unsupported and clarification cases.
- Kept the repaired Vietnamese DAAD query passing and restored the multi-document question about Year 2 curriculum and study in Germany after the source updates. All 13 data tests pass.

## Source and benchmark continuation

- Restored Vietnamese retrieval for DAAD funding while retaining the scholarship eligibility and exchange coverage. Added a regression test exercising all three queries against production retrieval.
- Added source locators and inspection dates for 43 further groups across admissions, programme descriptions, coursework, exchange, campus services and the library. The source review and automated audit reports identify remaining evidence gaps.
- Added 135 multilingual development probes and 36 critical boundary cases for scholarships, internship and thesis eligibility, medical documentation, module registration and TestAS. Dedicated development coverage increased from 31 to 76 groups.

## Second audit pass

- Added module registration and withdrawal with associated examination registration. Added thesis extension and language guidance and replaced older conflicting internship and thesis durations with scoped examination regulation guidance.
- Clarified 2026 international tuition exceptions and removed the misleading single-year applicability label from the 2025–2026 comparison. Added factual anchors for high-risk amounts, GPA operators, deadlines and submission destinations.
- Added development questions for all four frontend suggestions, recovered the previous stress questions, and froze an 18-query internal candidate. Added release gates for generated answers and independent review and recorded source audit status alongside retrieval metrics.
- The single serving workbook now generates 334 English and Vietnamese pages. All ten tests pass. The full evidence and release requirements remain open as documented in the data card.

## Initial overhaul, 2026-12-15

- Preserved existing group IDs and separated the cohort handbook lookup from the curriculum overview.
- Scoped paper TestAS component minima to Method 4 and digital TestAS weighting and component minima to Method 1. Added records for 2026 M2 documents, M1 registration, and previous-year M5 exam results. [VGU 2026 admissions](https://tuyensinh.vgu.edu.vn/nhaphoc-1)
- Compared the 2025 and 2026 listed tuition rates in one record, with an official source for each intake. [2025 admissions notice](https://vgu.edu.vn/documents/14921/10674296/TB%20Ve%20viec%20tuyen%20sinh%20dai%20hoc%20chinh%20quy%20nam%202025-VN_up%20moi1.pdf/741dbace-1995-4e77-8b38-10097dbf73e4#page=5)
- Preserved conflicting internship and thesis durations with a cohort-specific referral. Anchored prerequisites to the relevant articles and clarified who receives exam absence notification and medical evidence. [CSE examination regulation](https://vgu.edu.vn/documents/10192/2362585/CSE%2BSpecific%2BExam%2BRegulation-Annexes%2BA-B.pdf/18585d97-0158-435f-957f-90e4ea0325a3#page=5)
- Added claim-aware evaluation for selected scenarios, 41 internal development cases, source checks, quality checks, release gates and a live chatbot capture and grading workflow.
