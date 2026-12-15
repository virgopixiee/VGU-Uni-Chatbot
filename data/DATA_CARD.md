# VGU CSE data card

The corpus helps prospective applicants and current CSE students find official information about admissions, tuition, academic regulations, and university services. It contains 501 rows in 167 translation groups across 20 categories. The existing production application serves English and Vietnamese. The offline benchmark also covers German.

University admissions notices, fee tables, academic regulations, and administrative guidance are preferred sources. Historical fees and cohort policies retain their scope. Where published sources disagree, the corpus states the conflict and indicates who can confirm the applicable rule. The dataset cannot look up applications, live room availability, private records, or unpublished future figures.

## Measurement and limitations

| Acceptance evidence at six results | Before, legacy | After, legacy | After, claim-level |
|---|---:|---:|---:|
| English | 14/18 | 18/18 | 18/18 |
| Vietnamese | 8/18 | 17/18 | 18/18 |
| German, offline | 8/18 | 12/18 | 14/18 |

The original 137 cases remain available. The 1,526 development cases include at least two dedicated English and Vietnamese questions and one German question per group. English and Vietnamese each have 50 multi-document and 75 unsupported cases. Each of the 72 critical groups has three boundary questions in both serving languages. All four frontend prompts retrieve their required evidence.

All 501 rows have review notes, structured provenance fields and review dates. The audit checked 50 URLs. Thirteen manual checks tie claims to particular scanned or rendered documents and their fingerprints. The release gate accepted 12 of these for critical groups. The remaining check supports the standard-risk dormitory record. Decision 213 supersedes Decision 53 from 2026–2027. Decision 508 documents the room rates and deposit for that academic year. The June 2026 Finance notice governs the country list from semester one. [Source review ledger](eval/reports/source_review.json)

The frozen internal holdout has 200 scenarios and 400 English and Vietnamese cases. Each language contains 150 answerable cases and 50 cases requiring abstention or clarification. Codex authored the questions and rubrics. Review by an independent evaluator remains pending. Some rubrics require whole-answer snippets and deserve an additional claim-level review.

| Complete evidence at six results | English | Vietnamese | German offline |
|---|---:|---:|---:|
| General regression | 11/14 | 24/31 | 6/10 |
| Retained stress cases | 18/20 | 19/20 | — |
| Development | 513/600 | 430/600 | 127/176 |
| Internal holdout | 101/150 | 90/150 | — |
| Critical internal holdout | 66/93 | 66/93 | — |
| Multi-document internal holdout | 58/101 | 47/101 | — |

The holdout Wilson 95% intervals are 59.5–74.3% for English and 52.0–67.5% for Vietnamese. Twenty fixed permutations exposed 11 critical cases where successful retrieval depended on page order. Maximum overall drift was 1.02 percentage points in English, 0.50 in Vietnamese and 2.94 in offline German.

The automated rubric awards **73.00/100 in documented evidence**. Structure, factual review, freshness and benchmark coverage pass the data-side checker. Retrieval misses the required thresholds. Generated answers and refusals remain unmeasured because a real configured model was unavailable. Release remains blocked pending retrieval, live answer evaluation and independent assurance. [Release report](eval/reports/release.json) · [Retrieval breakdown](eval/reports/retrieval.json)

## Open coverage gaps

| Area | Remaining work |
|---|---|
| Admissions and tuition | Monitor the next intake and preserve round-specific dates, method requirements and the published country list. |
| Academic rules | Confirm which editions apply to each cohort. Check any amendments for progression, exams, graduation, and internship and thesis requirements. |
| Campus services | Expand verified coverage for transcript requests, transport and housing application and payment procedures. Use official channels for live prices and availability. |
| International study | Confirm program-specific selection, credit recognition, funding, and second-degree conditions. |
| Evaluation | Obtain independent review of the holdout and critical translations. Measure actual chatbot outputs and improve multi-document retrieval. |

See the [baseline](eval/reports/baseline.json) and [release report](eval/reports/release.json) for raw measurements.
