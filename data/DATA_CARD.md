# VGU CSE data card

The corpus helps prospective applicants and current CSE students find official information about admissions, tuition, academic regulations, and university services. It contains **543 rows** in **181 trilingual translation groups** (`en`, `vi`, `de`) across **20 categories**, including **77 critical groups**. The production application serves English and Vietnamese (**362 EN+VI pages**, `0` skipped), while the offline benchmark also evaluates German.

University admissions notices, fee tables, academic regulations, and administrative guidance are preferred sources. Historical fees, closed admission rounds, and cohort policies retain explicit scope. Where published sources disagree or remain unverified for a specific round, the corpus states the conflict or scope boundary and indicates who can confirm the applicable rule. The dataset cannot look up applications, live room availability, private student records, or unpublished future figures.

## Phase C coverage (`cse_172`–`cse_181`)

Ten new trilingual groups (30 rows) expand coverage across admissions, scholarships, examinations, graduation, campus services, and exchange funding:
- **Admissions & Cutoffs (`cse_172`–`cse_176`):** 2026 supplementary Method 4 (`M4`) thresholds (`SAT 1150`, `ACT 23`, `IBD 28`, `A-Level`/`WACE`/`SACE 70%`, `GED 165`, Int'l HS `70%` in `cse_172`), M4/M5 scoring rules, `250`-seat CSE quota, `15.00/30` graduation exam floor, and M1 TestAS tie-breakers (`cse_173`), Decision 213 Talent Scholarship score tiers (`cse_174`), the pre-2026 (`2023–2025`) & 2026 main-round final cutoff (`điểm chuẩn`) scope boundary distinguishing `09/07/2026` main-round application floors (`điểm sàn`) (`cse_175`, `CONDITIONAL`), and the claim-linked synthesis guide `cse_176_admissions_cutoffs_m4_guide`.
- **Academic & Student Services (`cse_177`–`cse_181`):** Academic leave (up to `4` semesters), program transfer, and deregistration under Decision 20 Art. 27 (`cse_177`); bilingual transcripts, Diploma Supplement, duplicates, and 1-year exam inspection under Decision 20 Arts. 29–31 (`cse_178`); 5-unit graduation clearance, colloquium, `1` repeat limit, and thesis submission package under Decisions 20 & 40 (`cse_179`); student ID card (`100,000` VND) and strap (`50,000` VND) replacement via ASA Room 218 under the 2024–25 fee notice (`cse_180`, `CONDITIONAL`); and DAAD Type 2 / WUS (`HMWEVL`) exchange funding reference and Decision 213 Art. 10 stackability (`cse_181`, `CONDITIONAL`).

## Source audit and provenance

All **543 rows** (`181/181` groups) carry structured `claim_evidence` identifiers, review notes, provenance fields, and review dates synchronized with the [source review ledger](eval/reports/source_review.json) (`workbook_sha256`: `8e00c36b72238d84b9104452efb01d9cd0b1a852972a5b101b3b945d5aa4b607`).

The live source audit checks **50 official URLs** (`*.vgu.edu.vn` and `*.frankfurt-university.de`, `0` failures):
- **29 anchored `accessible` URLs** (`source_anchors.json`, `0` `locator_unmatched`): includes the 5 promoted extractable PDFs (Decisions `20` and `40`, both CSE Module Handbooks, and Dormitory 2024–25 `#page=4`) plus newly anchored `hocbong`, the `09/07/2026` `điểm sàn` post, and `CSE, SPE, AIP.pdf`.
- **14 remaining manual source checks** (`13` critical accepted in `release.json`, `1` non-critical Decision `508`), covering `5` critical scanned PDFs, `8` critical Liferay JS-rendered pages, and `1` non-critical scanned PDF (`16 -> 14` total; `15 -> 13` critical). Eight expire `2026-12-29` and six expire `2026-12-30`; renewal templates are documented in the [manual source renewal checklist](eval/reports/manual_source_renewal_checklist.md).

## Measurement and limitations

| Acceptance evidence at six results (`20` answerable / `27` total per language) | `full@6` | `critical_full@6` | `single_fact@1` | `multi_document` |
|---|---:|---:|---:|---:|
| English | 20/20 (100.0%) | 12/12 | 13/14 (92.9%) | 7/7 |
| Vietnamese | 20/20 (100.0%) | 12/12 | 13/14 (92.9%) | 7/7 |
| German, offline | 20/20 (100.0%) | 12/12 | 14/14 (100.0%) | 7/7 |

Current benchmark suite counts total **1,859 active queries** (plus **400 frozen internal holdout cases**):
- **`development.jsonl` (`1,683` cases):** `741` EN (`662` answerable, `79` unanswerable), `741` VI (`662` answerable, `79` unanswerable), and `201` DE (`201` answerable). Every group (`181/181`) meets the `>= 2 EN / >= 2 VI / >= 1 DE` minimum, all `77` critical groups have `>= 3` boundary cases in EN and VI, and EN/VI each include `55` cross-hop and `79` unsupported cases.
- **`acceptance.jsonl` (`81` cases):** `27` EN, `27` VI, and `27` DE (`20` answerable and `7` unanswerable per language).
- **`eval.jsonl` (`77` general regression cases):** `21` EN (`18` answerable), `42` VI (`35` answerable), and `14` DE (`12` answerable).
- **`cross_year_live_audit.jsonl` (`18` cases):** `9` EN and `9` VI live-answer audit probes targeting 2026 SAT admission (`1150`) vs scholarship (`1280`/`1361`/`1451`), pre-2026 & 2026 main-round cutoff boundaries, 2027 future-year refusals, and the 4 Streamlit starter prompts.
- **`holdout_internal_v2.jsonl` (`400` archived cases):** `200` paired EN/VI scenarios (`150` answerable, `50` unanswerable per language), frozen and untouched (`holdout_cases: 0` in `coverage.json`).

| Complete evidence at six results (`release.json`) | English | Vietnamese | German offline |
|---|---:|---:|---:|
| Acceptance (`20` answerable / lang) | 20/20 (100.0%) | 20/20 (100.0%) | 20/20 (100.0%) |
| General regression (`eval`, `18`/`35`/`12` answerable) | 16/18 (88.9%) | 30/35 (85.7%) | 10/12 (83.3%) |
| Development (`662`/`662`/`201` answerable) | 618/662 (93.4%) | 555/662 (83.8%) | 159/201 (79.1%) |
| Development multi-document (`cross_hop`) | 49/55 (89.1%) | 37/55 (67.3%) | — |

All 4 Streamlit frontend starter prompts (`workflow_145_vi`, `workflow_147_vi`, `workflow_161_vi`, `workflow_166_vi`) pass (`cse_147` ranks `#1`). Twenty-seed bidirectional page-order permutations yield **0 `critical_order_sensitive_cases`** (`[]`), **`answerable_critical_negative_at_1 == 0`** across all suites, and maximum full-rate drift of **0.000000 in DE**, **0.007143 in EN**, and **0.005579 in VI**. Retrieval targets (`retrieval_targets_met`) are **`True` for `de`, `en`, and `vi`**, and `benchmark_overlaps` is `[]`.

The automated evidence rubric (v2) awards **76.0/100** (up from `73.0/100` prior to Phase E stability gains). Gates `A_structure`, `B_factual_integrity`, `C_freshness`, and `D_coverage` pass (`True`), and `stability` passes (`3.0/3.0`). Gates `E_retrieval`, `F_generated_answers`, and `G_independent_assurance` remain blocked solely because an externally authored `data/eval/holdout.jsonl` with independent `holdout-review.json` sign-off and live LLM Gate F capture have not yet been executed in this workspace. [Current release report](eval/reports/release.json) · [Coverage report](eval/reports/coverage.json) · [Source audit](eval/reports/source_audit.json)

## Open coverage gaps

| Area | Remaining work |
|---|---|
| Admissions and tuition | Monitor the 2027 intake announcements; preserve round-specific dates, method requirements, and the published Finance country list. |
| Academic rules | Confirm cohort-specific editions and any amendments for progression, exams, graduation, internship, and thesis requirements. |
| Campus services | Two outstanding workflows in `coverage.json`: `"Health insurance enrollment and claims"` and `"Full dormitory contract cancellation (portal-gated)"`. Renew the 14 manual source checks before `2026-12-29`/`2026-12-30`. |
| Independent assurance & Gate F | Author independent `data/eval/holdout.jsonl`, run live LLM Gate F capture via `data/run_live_eval.py`, and complete independent human grading and critical translation review (`holdout-review.json`). |

See [release.json](eval/reports/release.json), [coverage.json](eval/reports/coverage.json), [source_audit.json](eval/reports/source_audit.json), and [backend_retrieval_ceiling.md](eval/reports/backend_retrieval_ceiling.md) for raw measurements.
