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

The complete [source workbook](maintenance/master/source.xlsx) has 564 rows across 188 topics. Each topic has English, Vietnamese and German versions. Maintenance compares 295 structured claims across 53 official sources, including public HTML, browser-rendered pages and PDF documents. The [evidence manifest](maintenance/evidence.json) binds the workbook to the stored fingerprints. It contains no full document copies.

The [serving workbook](curated/knowledge_base_v4.xlsx) may contain fewer supported facts. A withdrawn claim stays in the source workbook for recovery. See the [current decision](maintenance/current.json), [claim states](eval/claim_state.jsonl) and [source report](eval/reports/source_audit.json). A machine comparison detects changes to previously recorded evidence. It cannot prove that every sentence was correct at the outset or that a newer policy does not exist elsewhere.

## Measurement and limitations

Use the [maintenance report](maintenance/report.json) for current counts. Each score gives the number of questions with all required evidence among the first six results and the total answerable questions. The [baseline](maintenance/baseline.json) keeps the original question counts and missed IDs. The 318 decision cases, the two supplemental rounds and the six first-year checks have separate failure counts. A retrieval match does not establish the accuracy of the generated reply.

The [release check](eval/reports/release.json) remains separate from local maintenance. Existing independent review and generated-answer requirements remain in force. Automatic source checks do not supply human approvals.

## Open coverage gaps

| Area | Remaining work |
|---|---|
| Admissions and tuition | Monitor the 2027 intake announcements; preserve round-specific dates, method requirements, and the published Finance country list. |
| Academic rules | Confirm cohort-specific editions and any amendments for progression, exams, graduation, internship, and thesis requirements. |
| Campus services | `cse_186_bus_service`, `cse_187_health_insurance_enrollment`, and `cse_188_dorm_cancellation_deposit` add official routing (`vgu.edu.vn/{en,vi}/bus`, ASA `studentaffairs@vgu.edu.vn`, Portal onboarding guide, `dorm.vgu.edu.vn`, Decision 508 deposit context) while leaving live bus schedules/fares, BHYT fee/deadline/claim steps, and individual early-cancellation outcomes portal/ASA-gated in `coverage.json`. Re-bind and renew the 14 manual source checks in `M3`. |
| Independent assurance & Gate F | Author independent `data/eval/holdout.jsonl`, run live LLM Gate F capture via `data/run_live_eval.py`, and complete independent human grading and critical translation review (`holdout-review.json`). |

See [release.json](eval/reports/release.json), [coverage.json](eval/reports/coverage.json), [source_audit.json](eval/reports/source_audit.json), and [backend_retrieval_ceiling.md](eval/reports/backend_retrieval_ceiling.md) for raw measurements.
