# Benchmark changes

All 137 original query IDs and questions remain. Workbook edits required updating affected exact offsets and snippets. The legacy comparator is reported alongside document-bound evidence scoring. Older cases without explicit claims retain their original span requirements under the document-bound scorer.

Four acceptance scenarios now have explicit claim requirements. The supplementary round uses the threshold and deadline claims, accepting the parallel official summary when it supplies the same detail. English eligibility uses the school average condition and V-ETEST minimum separately. Tuition requires support for both intakes and accepts the comparison record for 2026 as well as the standalone row. Housing permits either the portal or the Dormitory Management Board referral. A supporting alternative is no longer treated as a hard negative.

The development fixture was authored during this overhaul. It includes 13 three-language scenarios, plus two cohort-clarification cases. The independent release fixture is absent. This is an explicit gate failure, and no internal fixture substitutes for it.

## Second audit pass

The original queries and their pre-overhaul report are retained. Existing exact anchors were relocated where necessary. Legacy gold spans are also represented as document-bound required evidence when the fixture lacked an explicit claim structure. Some requirements still use whole answers and need narrower, independently reviewed fact spans. Added frontend, workflow and stress questions to development. The frozen 18-case holdout candidate is internal and insufficient for release certification.

## Source and benchmark continuation

The original Vietnamese DAAD query and its evidence requirements were preserved. Workbook title changes restored the original result, and a regression test now checks the related exchange and scholarship cases. The 135 new multilingual development probes and 36 critical boundary cases are internal. Several probes still use full-answer evidence. The holdout candidate remains exactly as frozen, including its original workbook hash. Later runs report the current-workbook result separately through the release report.

## Dedicated development coverage

All knowledge groups now have a dedicated question in each language. The original Vietnamese regression queries and supporting evidence remain unchanged. The new related cases cover multi-topic student needs and common unsupported requests. The late-enrolment case now checks the official coordinator and Moodle referral, following removal of the unsupported implication that specific catch-up materials are provided. The two-case-per-group serving-language minimum and the release holdout sample remain open.

## Expanded benchmark composition

Added 304 dedicated English and Vietnamese questions, 76 multi-document cases, 124 unsupported or clarification cases, and 72 critical boundary cases. The development suite now meets the per-group question minimum and both serving-language composition minima for multi-document and unsupported items. Some questions still rely on full-answer evidence. The holdout candidate and historical suites retain their previous questions.

## Critical boundary coverage and internal holdout

Added 324 boundary questions for the remaining 54 critical groups. All 72 critical groups now have three boundary questions in English and three in Vietnamese. Added 12 probes for the updated scholarship regulation, dormitory charges and tuition-country list. All 137 historical regression questions and the 40 retained stress questions remain.

The second internal holdout contains 200 bilingual scenarios and 400 cases. Each serving language contributes 150 answerable and 50 unsupported or clarification cases, including 93 critical answerable and 35 critical unsupported or clarification cases. The first 18 questions and rubrics carry forward. Codex authored and froze the candidate before the larger retrieval run. The release checker detected zero cross-suite or workbook-title overlaps at its configured thresholds. Some evidence spans still cover complete answers.

Decisions 213 and 508 required corpus updates. The exact offsets moved for five general regression, three acceptance, 18 development and eight holdout cases. Their reference text and scoring rules remain in place. The candidate manifest records the pre-migration fixture and corpus hashes. Title edits used regression and development cases. See the archived candidate history below.

## December 16, 2026 — Method 1 admissions boundaries

Added six English and Vietnamese development cases for a Digital TestAS component score of 49, the graduation examination threshold and exemptions, and the other selection requirements after scoring 50 in both components. Each case uses short claims tied to a specific serving record. The cases flag the supplementary M4 TestAS record as a distractor. Existing cases and their original evidence remain intact.

## Merit and dormitory evidence migration

Rebound policy evidence to the corrected answer spans for 44 existing cases. All prompts, scenario IDs, splits and answerability labels are unchanged. Decision 53 questions retain historical evidence. For the historical dormitory comparison, the current FAQ supports the official referral and the archived rates FAQ supplies the per-person requirement. The policy-only comparison preserved the complete-at-six result of every existing case. Added six development cases for the newly sourced utility and administrative fees. The [migration report](policy_span_migration.json) lists affected case IDs and workbook hashes.

## Tuition and extension instructions

Corrected or rebased evidence for 121 existing cases against the current tuition documents. Questions that assumed paper drop-off, PDF submission or former signature instructions remain available as checks of how the bot handles those assumptions. Their evidence now points to the current form and published requirements. Added nine development cases for the semester payment dates, full payment of prior fees as a condition for approval and the published response window. [Migration report](tuition_span_migration.json)

## Signed CSE examination regulations

Added 18 cases across English, Vietnamese and German covering regulatory and overview durations, accepted exam absence, automatic module registration, exam-only withdrawal and thesis extension timing. Existing prompts, spans and claims remain intact. In the controlled workbook-only comparison, the German module-registration prompt and one English thesis-extension boundary case recovered complete evidence. The pre-existing regression, acceptance and development cases showed no new losses at six on the normal page order.

## Phase 3 — Narrow atomic spans, critical hard negatives & holdout archival

- Replaced whole-answer and multi-clause gold/claim spans across `data/eval/development.jsonl`, `data/eval/acceptance.jsonl`, and `data/eval/eval.jsonl` with narrow verbatim fact-bearing substrings anchored in `data/curated/knowledge_base_v4.xlsx`, keeping all query texts unchanged. Exact whole-answer spans dropped to `0.0%` (`0/1813` dev, `0/103` acceptance, `0/99` eval), near-whole spans (`>=75%` of answer) dropped to `3.1%` dev / `5.8%` acceptance / `0.0%` eval (`3.1%` overall), and `scoring_integrity` rose to `4.000/4.000` (`1.0000`).
- Registered matching `corpus_section` (`cse_141`–`cse_153`) rows as scoped `claims[].alternatives[]` with narrow verbatim spans where they provide the complete scoped claim in the same language.
- Populated domain-appropriate same-language `hard_negatives` on `100%` (`902/902`, up from `33/902`) of critical answerable cases in `data/eval/development.jsonl` (covering intake-year, admission-method, scholarship-decision, internship-vs-thesis, contact-routing, and English-route distractors).
- Archived the internal holdout fixture `data/eval/holdout.jsonl` to `data/eval/holdout_internal_v2.jsonl` without inspection or tuning; `coverage.json` now reports `holdout_cases: 0` and `holdout_sha256: null`.

## Phase 4 — Synthesis guide coverage & scoped alternatives

- Added 20 dedicated `development.jsonl` cases (`2` EN, `2` VI, `1` DE per new `corpus_section` guide: `cse_168_contacts_routing_guide`, `cse_169_exams_registration_guide`, `cse_170_internship_thesis_guide`, `cse_171_degree_recognition_guide`) with narrow verbatim fact spans.
- Registered `cse_168`–`cse_171` as scoped `claims[].alternatives[]` (with matching `acceptable_groups` entries) across 222 `development.jsonl` cases (232 alternative registrations) and 2 `eval.jsonl` cases (`q_noisy_10`, `q_cross_07`) where the synthesis guide contains the exact verbatim fact span, leaving all existing queries and gold spans unchanged.

## Phase D & Phase F — Cross-year SAT/cutoff benchmarks, live audit suite & test coverage (`44` tests)

- **Benchmark Suite Additions (`1,859` active cases + `400` frozen archive):**
  - `data/eval/development.jsonl` (`1,585 -> 1,683`, `+98` cases): added `>= 2 EN`, `>= 2 VI`, `>= 1 DE` answerable queries per new Phase C group (`cse_172`–`cse_181`), `>= 3 EN` and `>= 3 VI` `boundary` cases for every new critical group (`cse_172`–`cse_176`, bringing critical boundary coverage to `77/77` groups in EN and VI), colloquial/noisy queries, `hard_negatives` on 100% of new critical answerable cases, `cse_176_admissions_cutoffs_m4_guide` registrations in `claims[].alternatives[]` / `acceptable_groups`, and adjacent-year `2027` unanswerable probes (`p7_unans_2027_sat_*`, `p7_unans_2027_schol_*`). Composition: `741` EN (`662` answerable, `79` unanswerable, `55` cross-hop), `741` VI (`662` answerable, `79` unanswerable, `55` cross-hop), `201` DE (`201` answerable).
  - `data/eval/acceptance.jsonl` (`72 -> 81`, `+9` cases; `27` EN / `27` VI / `27` DE, `20` answerable + `7` unanswerable per language): added 3 paired trilingual scenarios (`acc_m4_sat_2026_1150`, `acc_pre2026_cutoff_boundary`, `acc_future_2027_sat_m5`).
  - `data/eval/eval.jsonl` (`65 -> 77`, `+12` cases; `21` EN / `42` VI / `14` DE): added cross-year SAT admission vs scholarship, pre-2026 cutoff boundary, academic leave/transfer, transcript, graduation clearance, student ID replacement, and 2027 refusal cases.
  - `data/eval/cross_year_live_audit.jsonl` (`18` cases; `9` EN + `9` VI): curated Gate F live-answer audit suite testing 2026 SAT `1150` admission vs `1280`/`1361`/`1451` Talent Scholarship tiers (`1200` SAT trap), `2023–2025` & `2026` main-round cutoff boundary (`cse_175`), `2024` & `2027` refusals, and all 4 Streamlit starter prompts (`cse_166`, `cse_145`, `cse_161`, `cse_147`).
- **Span Integrity, Overlap & Archive Invariants:**
  - **`0%` whole-answer spans on multi-sentence answers** across all suites (`0/4,621` span entries in `development`, `0/263` in `acceptance`, `0/262` in `eval`, `0/40` in `cross_year_live_audit`; `scoring_integrity: 4.0/4.0`).
  - `benchmark_overlaps == []` across all active suites and serving titles.
  - `data/eval/holdout_internal_v2.jsonl` (`400` cases) remains 100% untouched (`git diff` empty; `holdout_cases: 0` in `coverage.json`).
- **Unit & Mutation Test Coverage (`28 -> 44` tests in `data/tests/`):**
  - `data/tests/test_claims.py` (`11` tests): adds SAT admission `1150` swapped with scholarship `1280` mutation test and cross-year intake cutoff swap (`2025` vs `2026` / `2026` supplementary vs `2023–2025` boundary) mutation test.
  - `data/tests/test_quality.py` (`16` tests): updates `acceptance` case count assertions (`81` total / `27` per language) and adds self-contained prompt-injection / length (`<= 2000`) / Base64-token (`>= 16` chars) safety checks across `development.jsonl`, `acceptance.jsonl`, and `eval.jsonl`.
  - `data/tests/test_source_checks.py` (`5` tests): adds `classify()` regression test with a `pypdf` mock page returning `extract_text() == None` alongside a text page.
  - `data/tests/test_live_eval.py` (`12` tests): validates `run_live_eval.py` provider/model detection, `pages.json` parity, offline mocked-HTTP dry-run capture without fabricating grades, and `cross_year_live_audit.jsonl` schemas, spans, overlaps, and `ChatRequest` length bounds (`2 <= len(question) <= 1000`).



## Archived candidate history and stress coverage

The earlier internal candidate expanded 18 frozen cases to 400 cases in 200 bilingual pairs. It had no independent review. Decisions 213 and 508 shifted eight evidence offsets without changing the intended answers. The historical fixture digest was `3b3a214d567fefc76a3a808ee27dc798e5b62cc3d539196e63243cfa1229c90e` against workbook `4f42d179c97d3d0a815fd37a8726892dbec42dd2e32995be74b20933f918a8e2`. Preserve this designation separately from any future release evaluation. The original manifest and migration details are available at revision `fb44875`.

All 40 stress IDs (01–20, English and Vietnamese), questions, language codes and target groups match [development.jsonl](../development.jsonl). Use those records for stress cases. All 100 questions in the earlier pipe-delimited list match the [question bank](../../research/question-bank.csv) in order. The inventory generator deliberately narrowed case 17 from groups 28 and 32 to 28, and case 18 from groups 30 and 32 to 30. Preserve these overrides.

## Reverted Vietnamese title trial

Five title changes for groups 061, 043, 038, 041 and 044 were selected using development, regression and acceptance cases. The trial gained 14 development hits within six with no regression-suite losses. Vietnamese internal candidate hits fell from 90 to 87 and critical hits from 66 to 63. Group 041 also overlapped a development question. The changes were reverted. The original report at revision `fb44875` records the exact wording and permutation failures.


## SAT bridge boundary coverage

Added six public English/Vietnamese development boundary cases for the newly served critical group `cse_247_sat_admission_vs_talent_threshold`: 1279 vs the 1280 lowest scholarship threshold (with the separate 1150 application floor), 1360/1361 Type C/Type B, and 1450/1451 Type B/Type A. Each case uses the bridge’s verbatim evidence spans. Prior IDs, questions, miss sets, thresholds and release gates are unchanged. The fixture digest and reason are recorded in `data/maintenance/baseline.json`.
