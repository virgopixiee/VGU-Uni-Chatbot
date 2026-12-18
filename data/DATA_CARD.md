# VGU CSE data card

The corpus helps prospective applicants and current CSE students find official information about admissions, tuition, academic regulations, and university services. It contains **564 rows** in **188 trilingual translation groups** (`en`, `vi`, `de`) across **20 categories**, including **77 critical groups**. The production application serves English and Vietnamese (**376 EN+VI pages**, `0` skipped), while the offline benchmark also evaluates German.

University admissions notices, fee tables, academic regulations, and administrative guidance are preferred sources. Historical fees, closed admission rounds, and cohort policies retain explicit scope. Where published sources disagree or remain unverified for a specific round, the corpus states the conflict or scope boundary and indicates who can confirm the applicable rule. The dataset cannot look up applications, live room availability, private student records, or unpublished future figures.

## Phase C coverage (`cse_172`–`cse_181`)

Ten new trilingual groups (30 rows) expand coverage across admissions, scholarships, examinations, graduation, campus services, and exchange funding:
- **Admissions & Cutoffs (`cse_172`–`cse_176`):** 2026 supplementary Method 4 (`M4`) thresholds (`SAT 1150`, `ACT 23`, `IBD 28`, `A-Level`/`WACE`/`SACE 70%`, `GED 165`, Int'l HS `70%` in `cse_172`), M4/M5 scoring rules, `250`-seat CSE quota, `15.00/30` graduation exam floor, and M1 TestAS tie-breakers (`cse_173`), Decision 213 Talent Scholarship score tiers (`cse_174`), the pre-2026 (`2023–2025`) & 2026 main-round final cutoff (`điểm chuẩn`) scope boundary distinguishing `09/07/2026` main-round application floors (`điểm sàn`) (`cse_175`, `CONDITIONAL`), and the claim-linked synthesis guide `cse_176_admissions_cutoffs_m4_guide`.
- **Academic & Student Services (`cse_177`–`cse_181`):** Academic leave (up to `4` semesters), program transfer, and deregistration under Decision 20 Art. 27 (`cse_177`); bilingual transcripts, Diploma Supplement, duplicates, and 1-year exam inspection under Decision 20 Arts. 29–31 (`cse_178`); 5-unit graduation clearance, colloquium, `1` repeat limit, and thesis submission package under Decisions 20 & 40 (`cse_179`); student ID card (`100,000` VND) and strap (`50,000` VND) replacement via ASA Room 218 under the 2024–25 fee notice (`cse_180`, `CONDITIONAL`); and DAAD Type 2 / WUS (`HMWEVL`) exchange funding reference and Decision 213 Art. 10 stackability (`cse_181`, `CONDITIONAL`).

## First-Year & Campus Services batch (`cse_182`–`cse_188`) + P0–P2 quality fixes

Seven new trilingual `standard`-risk groups (21 rows) plus 15 targeted P0–P2 group updates strengthen Foundation Year curriculum/support clarity, formatting-contract compliance, and student services coverage without changing the 77 critical groups:
- **Foundation Year & Curriculum (`cse_182`–`cse_185`):** `cse_182_fy_academic_writing_2` (`60EAP004` evidence-based research writing and referencing/citation techniques, checking class briefs rather than assuming one universal citation tool or source count), `cse_183_fy_intro_programming` (`60SCI025` Python emphasis & practical coding exercises, distinct from `60SCI026` and later `C`/`C++`/`Java` modules), `cse_184_fy_exploring_cs` (`60SCI026` survey of algorithmic paradigms, data representation, computer networks, and AI; explicitly noting no published chapter list or exam scope), and `cse_185_fy_applied_math` (`CONDITIONAL`, scoped strictly to public Moodle category 270 `60SCI003` and LCFY Regulation p. 16 probability under `Engineering Mathematics 2` with no universal chapter list or exam scope).
- **Campus & Support Services (`cse_186`–`cse_188`):** `cse_186_bus_service` (official `/vi/bus` and `/en/bus` shuttle links, noting live seat availability, stop times, and fares must be checked via current notices/ASA), `cse_187_health_insurance_enrollment` (`CONDITIONAL`, ASA `studentaffairs@vgu.edu.vn` and Portal onboarding routing while BHYT fee/deadline/claim steps remain ASA/portal-gated), and `cse_188_dorm_cancellation_deposit` (`CONDITIONAL`, Dormitory Information Portal `https://dorm.vgu.edu.vn/`, DMB routing, and Decision 508 two-month deposit reference).
- **P0–P2 Quality & Formatting Contract:** Wired `formatting_contract_issues()` into `data/quality.py:quality_issues()` (now `0` issues across all 564 rows, removing bare `"Yes."`/`"Có."`/`"Ja."` on `cse_126_internship_confirmation` and tightening `cse_007`, `cse_008`, `cse_033`, `cse_034`, `cse_036`, `cse_038`, `cse_059`, `cse_061`, `cse_086`, `cse_087`, `cse_107`, `cse_141`, `cse_148`, `cse_161`).

## Source audit and provenance

All **564 rows** (`188/188` groups) carry structured `claim_evidence` identifiers, review notes, provenance fields, and review dates synchronized with the [source review ledger](eval/reports/source_review.json) (`workbook_sha256`: `f62bf725ef0c9e9a5a21f9094fe81c382bb7773cf76412e4a591bae41bf0d78a`).

The synchronized `2026-12-18` live source audit ([source_audit.json](eval/reports/source_audit.json)) monitors **53 official URLs** (`*.vgu.edu.vn` and `*.frankfurt-university.de`):
- **22 `accessible` URLs**, **2 `manual_render` URLs** (`vgu.edu.vn/en/bus`, `vgu.edu.vn/vi/bus`), and **29 `unavailable` URLs** (transient `vgu.edu.vn` HTTP `502` / `ReadTimeout` errors during the `2026-12-18` audit pass), with **0 `unanchored_accessible_urls`**.
- **29 anchored `accessible` URLs** in `data/eval/source_anchors.json` (`0` unmatched in `data/validate.py --strict`), expanded with Moodle category 270 course codes (`60EAP004`, `60SCI025`, `60SCI026`, `60SCI003`, `60GER001`–`60GER004`) and LCFY Regulation EN anchors (`Art. 1.3`, `6.1–6.2`, `9.3`, `pp. 10–18`).
- **295 `claim_state` records** in `data/eval/claim_state.jsonl`: **`108` `supported`**, **`20` `known_uncertainty`**, and **`167` `unavailable`**.
- **14 manual source checks** in `data/eval/reports/manual_source_checks.json` remain unbound (`manual_source_checks_accepted: []`, `unresolved_critical_source_urls: 18`) until manual re-verification against the updated `workbook_sha256`.

## Measurement and limitations

| Acceptance evidence at six results (`20` answerable / `27` total per language) | `full@6` | `critical_full@6` | `single_fact@1` | `multi_document` |
|---|---:|---:|---:|---:|
| English | 20/20 (100.0%) | 12/12 | 13/14 (92.9%) | 7/7 |
| Vietnamese | 20/20 (100.0%) | 12/12 | 13/14 (92.9%) | 7/7 |
| German, offline | 20/20 (100.0%) | 12/12 | 14/14 (100.0%) | 7/7 |

Current benchmark, inventory, and evaluation suite counts total **2,312 active benchmark/matrix queries** plus **400 frozen internal holdout cases** (and **51 unit/pytest tests** in `data/tests/`):
- **`development.jsonl` (`1,718` cases):** `755` EN (`676` answerable, `79` unanswerable), `755` VI (`676` answerable, `79` unanswerable), and `208` DE (`208` answerable). Every group (`188/188`) meets the `>= 2 EN / >= 2 VI / >= 1 DE` minimum, all `77` critical groups have `>= 3` boundary cases in EN and VI, and EN/VI each include `55` cross-hop and `79` unsupported cases (`35/35` new `dev_182`–`dev_188` cases pass at `full@6`).
- **`acceptance.jsonl` (`81` cases):** `27` EN, `27` VI, and `27` DE (`20` answerable and `7` unanswerable per language).
- **`eval.jsonl` (`77` general regression cases):** `21` EN (`18` answerable), `42` VI (`35` answerable), and `14` DE (`12` answerable).
- **`cross_year_live_audit.jsonl` (`18` cases):** **`7` EN and `11` VI** live-answer audit probes targeting 2026 SAT admission (`1150`) vs scholarship (`1280`/`1361`/`1451`), pre-2026 & 2026 main-round cutoff boundaries, 2027 future-year refusals, and the 4 Streamlit starter prompts.
- **`first_year_inventory.jsonl` (`56` records):** Audited Foundation Year course inventory and public LCFY/Moodle coverage records.
- **`decision_matrix.jsonl` (`318` cases) & `saturation_round_1/2.jsonl` (`50+50` cases):** Matrix across `12` families / `36` student/parent decisions (`150` EN, `168` VI; `EN 114/114 = 100.0%`, `VI 127/132 = 96.2%`, `critical 100.0%` in both EN and VI; `4/6` `scope_checks_121_126.json` passed; `112` distinct matrix-required claims: `31` `supported`, `16` `known_uncertainty`, `65` `unavailable`; `failure_diagnostics.jsonl`: `40` failures — `25` `competing_evidence`, `7` `missing_evidence`, `8` `retrieval_miss`), plus saturation rounds (`EN 25/25` & `24/24`; `VI 18/22 = 81.8% -> 22/24 = 91.7%`; `2 -> 1` new in-scope decisions, `0` new critical gaps). See [decision_matrix_report.json](eval/reports/decision_matrix_report.json).
- **`holdout_internal_v2.jsonl` (`400` archived cases):** `200` paired EN/VI scenarios (`150` answerable, `50` unanswerable per language), frozen and untouched (`holdout_cases: 0` in `coverage.json`).

| Complete evidence at six results (`release.json`) | English | Vietnamese | German offline |
|---|---:|---:|---:|
| Acceptance (`20` answerable / lang) | 20/20 (100.0%) | 20/20 (100.0%) | 20/20 (100.0%) |
| General regression (`eval`, `18`/`35`/`12` answerable) | 16/18 (88.9%) | 30/35 (85.7%) | 10/12 (83.3%) |
| Development (`676`/`676`/`208` answerable) | 631/676 (93.3%) | 570/676 (84.3%) | 165/208 (79.3%) |
| Development multi-document (`cross_hop`) | 49/55 (89.1%) | 37/55 (67.3%) | — |

All 4 Streamlit frontend starter prompts (`workflow_145_vi`, `workflow_147_vi`, `workflow_161_vi`, `workflow_166_vi`) pass (`cse_147` ranks `#1`), and `workflow_167_en` passes (`cse_167_thesis_extension_en` at rank `#6`, `missing_claims: []`). Original pre-M2 Vietnamese development cases hold `556/662` (`84.0%` vs `555/662` baseline, no decline). Twenty-seed bidirectional page-order permutations yield **0 `critical_order_sensitive_cases`** (`[]`), **`answerable_critical_negative_at_1 == 0`** across all suites, **`language_mismatches == 0`** across `eval`, `acceptance`, and `development`, and maximum full-rate drift of **0.004167 in DE**, **0.007003 in EN**, and **0.006840 in VI**. Retrieval targets (`retrieval_targets_met`) are **`True` for `de`, `en`, and `vi`**, and `benchmark_overlaps` is `[]`. First-year probes (`data/research/first-year-candidate.csv`) recover `cse_182`, `cse_183`, `cse_184`, and `cse_185` at ranks 1–3 on FY writing, citation, programming (`60SCI025`), CS survey (`60SCI026`), and applied math (`60SCI003`) probes (e.g., 101, 105, 106, 113, 114, 116, 117, 118, 119, 120).

Release gate status in [release.json](eval/reports/release.json) (`2026-12-18`, `status: "blocked"`, `rubric_evidence_score: 68.48`, `baseline_snapshot.json` `snapshot_parity_ok: true` with `376` EN+VI pages and live LLM `unavailable`): Gates `A_structure`, `B_factual_integrity`, and `D_coverage` pass (`True`), and `stability` passes (`3.0/3.0`). `C_freshness` is `False` due to unbound `manual_source_checks.json` (`0` accepted) and `29` `unavailable` `vgu.edu.vn` URLs (`502` / `ReadTimeout`), while `E_retrieval`, `F_generated_answers`, and `G_independent_assurance` remain `False` until `holdout.jsonl`, `holdout-review.json`, and live LLM Gate F capture are completed. [Current release report](eval/reports/release.json) · [Coverage report](eval/reports/coverage.json) · [Source audit](eval/reports/source_audit.json) · [Decision matrix report](eval/reports/decision_matrix_report.json)

## Open coverage gaps

| Area | Remaining work |
|---|---|
| Admissions and tuition | Monitor the 2027 intake announcements; preserve round-specific dates, method requirements, and the published Finance country list. |
| Academic rules | Confirm cohort-specific editions and any amendments for progression, exams, graduation, internship, and thesis requirements. |
| Campus services | `cse_186_bus_service`, `cse_187_health_insurance_enrollment`, and `cse_188_dorm_cancellation_deposit` add official routing (`vgu.edu.vn/{en,vi}/bus`, ASA `studentaffairs@vgu.edu.vn`, Portal onboarding guide, `dorm.vgu.edu.vn`, Decision 508 deposit context) while leaving live bus schedules/fares, BHYT fee/deadline/claim steps, and individual early-cancellation outcomes portal/ASA-gated in `coverage.json`. Re-bind and renew the 14 manual source checks in `M3`. |
| Independent assurance & Gate F | Author independent `data/eval/holdout.jsonl`, run live LLM Gate F capture via `data/run_live_eval.py`, and complete independent human grading and critical translation review (`holdout-review.json`). |

See [release.json](eval/reports/release.json), [coverage.json](eval/reports/coverage.json), [source_audit.json](eval/reports/source_audit.json), and [backend_retrieval_ceiling.md](eval/reports/backend_retrieval_ceiling.md) for raw measurements.
