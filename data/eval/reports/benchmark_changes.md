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

Decisions 213 and 508 required corpus updates. The exact offsets moved for five general regression, three acceptance, 18 development and eight holdout cases. Their reference text and scoring rules remain in place. The candidate manifest records the pre-migration fixture and corpus hashes. Title edits used regression and development cases. [Candidate manifest](holdout_candidate.json)
