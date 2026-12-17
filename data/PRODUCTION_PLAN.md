# VGU CSE production plan

Decision on 16 December 2026 for `codex/data` Phases A–G (**543 rows / 181 groups**, workbook `sha256`: `8e00c36b72238d84b9104452efb01d9cd0b1a852972a5b101b3b945d5aa4b607`) — **hold release until Gates E–G pass with external holdout, live Gate F capture, and independent assurance**. All writes stay strictly inside `data/` on `codex/data`. Keep one canonical serving workbook, `curated/knowledge_base_v4.xlsx`, one `Sheet1`, its 29 columns, stable IDs, and all three translations (`en`, `vi`, `de`). Use the existing loader, router, ranker, and API unchanged. English and Vietnamese are served (`362` pages, `0` skipped); German is evaluated offline.

## Current Release Gate & Readiness Status (Post-Phase F)

Automated evidence score: **`76.0 / 100`** (`rubric_version: 2`, up from `73.0 / 100` pre-Phase-E).

| Gate / Check | Status | Current Measurement / Blocker |
|---|---|---|
| `A_structure` | **PASS** (`true`) | `543` rows / `181` groups, `0` quality issues, `362` EN+VI served pages (`0` skipped). |
| `B_factual_integrity` | **PASS** (`true`) | `181/181` groups with structured `claim_evidence`, ledger matches workbook, `0` critical anchor/unit mismatches. |
| `C_freshness` | **PASS** (`true`) | `50/50` URLs OK (`29` anchored `accessible`, `0` `locator_unmatched`, `14` valid manual checks / `13` critical accepted). |
| `D_coverage` | **PASS** (`true`) | `181/181` groups meet dev minimum (`1,683` dev, `81` acceptance, `77` eval, `18` live audit), `77/77` critical boundary sets, `0%` whole-answer multi-sentence spans, `benchmark_overlaps == []`. |
| `E_retrieval` | **BLOCKED solely on external holdout** (`false`) | `retrieval_targets_met`: `de: True`, `en: True`, `vi: True`; `stability: PASS (3.0/3.0)` (`de` drift `0.000000`, `en` `0.007143`, `vi` `0.005579`); `critical_order_sensitive_cases: []`; `answerable_critical_negative_at_1 == 0`; `4/4` frontend prompts pass. Gate flag stays `false` (`rubric_components['retrieval']: 0`) solely until an externally authored `data/eval/holdout.jsonl` + independent `data/eval/holdout-review.json` are supplied. |
| `F_generated_answers` | **BLOCKED (unmeasured)** (`false`) | Workspace has no reachable configured Ollama/Gemini model (`end_to_end.status: "unmeasured"`, `rubric_components['generated_answer_evidence']: 0`). |
| `G_independent_assurance` | **BLOCKED** (`false`) | Requires external `data/eval/holdout.jsonl`, independent `data/eval/holdout-review.json` (`data/eval/holdout_authoring_guide.md`, `data/eval/holdout_review_template.json`), and independent human grading of live Gate F responses. |

- **Manual Source Renewal (`2026-12-29` / `2026-12-30`):** [manual_source_renewal_checklist.md](eval/reports/manual_source_renewal_checklist.md) covers all **14** expiring manual checks (`13` critical + `1` non-critical; `8` expiring `2026-12-29`, `6` expiring `2026-12-30`) with exact URLs, locators, and copy-paste JSON templates.

## Gate F Live Answer Capture Launch Instructions

Run from the repository root (`c:\Users\chatbot xxx`) strictly using `data/run_live_eval.py`:

- **Check environment & `pages.json` parity without starting a server:**
  ```powershell
  python data/run_live_eval.py --check-only
  ```
- **Offline dry-run self-test (mocked HTTP transport, zero fabricated grades):**
  ```powershell
  python data/run_live_eval.py --dry-run --suite all
  ```
- **One-line live launch with Ollama (PowerShell):**
  ```powershell
  $env:OLLAMA_MODEL="..."; python data/run_live_eval.py --suite all
  ```
- **One-line live launch with Gemini (PowerShell):**
  ```powershell
  $env:LLM_PROVIDER="gemini"; $env:GEMINI_MODEL="gemini-2.5-flash"; $env:GEMINI_API_KEY="..."; python data/run_live_eval.py --suite all
  ```

Append `--capture-output` (defaults to gitignored `data/eval/reports/live_eval_<suite>_<timestamp>.json`) to persist raw captures, or pass `--url http://localhost:8000` to target an already-running local server. Note that `acceptance` + `cross_year_live_audit` capture verifies live grounding and cross-year/SAT boundary behavior, while `check_release.py` `answer_gate()` strictly requires `suite == "holdout"` with independent human grades (`evaluate_answers.py --capture <file> --grades <grades>`).

## Dataset-Only Sync to `main` Runbook

When promoting only the verified serving workbook from `codex/data` to `main` (without bringing offline `data/` scripts/benchmarks or touching backend/frontend code):

```powershell
git checkout main
git pull --ff-only origin main
git checkout codex/data -- data/curated/knowledge_base_v4.xlsx
python scripts/build_pages.py
```

Post-sync verification on `main`:
1. Confirm `python scripts/build_pages.py` builds **`362` EN+VI pages** and **`0` skipped** (`181` groups x `2` serving languages).
2. Confirm `git status --short` shows **ONLY `data/curated/knowledge_base_v4.xlsx`** modified (plus disposable `data/pages.json` if rebuilt locally and not gitignored).

## Phased Implementation Roadmap (Phases 0–5, Historical Context)

- **Phase 0 (Canonical Rename, Note Hygiene, Locale URL Cleanup & Immediate Fixes):** Rename `curated/knowledge_base v2.xlsx` to `curated/knowledge_base_v4.xlsx`, scrub internal search-index provenance and `"confirm"` leakage from `VERIFIED` notes, populate localized notes on all `needs_confirmation` rows, canonicalize all 42 non-canonical Liferay locale URL groups (`/en_GB/`, `/lo/`, `/eu/`, `/pt/`), strip raw `/lo/` URLs from `answer`s, fix `cse_062_partner_fee_en` (`"EUR 560"`), clear duplicate `secondary_source == source` (`cse_072`, `cse_148`), align `cse_147` titles, and backfill `last_verified` (`cse_161`, `162`, `166`, `167`).
- **Phase 1 (Validation, Gate & Rubric Hardening, Report Compaction & Evaluator Compatibility):** Add note/URL/temporal/numeric-drift guards to `data/quality.py`; close the 4 rubric loopholes, monitor all 50 URLs in Gate C, split `answerable_critical_negative_at_1` vs `unanswerable_adjacent_topic_at_1`, add bidirectional permutation checks, compact `release.json` (`< 50 KB`), auto-generate `coverage.json`, and gitignore `release_details.json` via `data/.gitignore`; update `evaluate_answers.py` citation parsing and decouple `evaluate.py` from eager `import main`.
- **Phase 2 (Complete Structured Claim Provenance & Accessible URL Anchors):** Complete `claim_id` provenance and `answer_anchor`s across all 72/72 critical groups and remaining 95 standard/informational groups (`167/167`), re-scope expired 2026 round groups (`cse_049`, `050`, `146`, `160`) to `historical`, reconcile `source_review.json`, and anchor all 21/21 accessible URLs in `source_anchors.json`.
- **Phase 3 (Benchmark Repair):** Reduce whole-answer gold spans to `< 15%` across `development.jsonl`, `acceptance.jsonl`, and `eval.jsonl`, populate `hard_negatives` on 100% of critical answerable dev cases, and archive `holdout.jsonl` to `holdout_internal_v2.jsonl`.
- **Phase 4 (Disciplined Dev-Only Retrieval Optimization & Residual Ceiling Memo):** Fix the 3 answerable critical `hard_negative_at_1` confusions (`dev_165_vi`, `dev_165_de`, `dev_125_vi`), add 4 claim-linked `corpus_section` workflow guides (`cse_168`–`cse_171`), strengthen existing `corpus_section` entries, apply dev-only lexical alignment without keyword stuffing or benchmark overlap, and publish `data/eval/reports/backend_retrieval_ceiling.md`.
- **Phase 5 (Out of Scope for Autonomous Run — External Human Sign-Off & Live Gate F):** Independent human review of critical translations/sources, fresh independent holdout authoring, and live LLM Gate F evaluation.

## Reproduced baseline (pre-Phase 0 `knowledge_base v2.xlsx` snapshot)

Strict validation succeeded and 15 tests passed. A fresh release run returned exit 1 and exactly reproduced [release.json](eval/reports/release.json), including hashes, rankings and failed cases. Gates A–D passed under the existing checks. E failed, F is unmeasured and G lacks independent assurance. The automated evidence score is 73/100. The earlier industry and project assessments used different methods and should remain separate. With the current weights, absent live and independent evidence caps the score at 83 even if every other check passes.

The corpus has 167 groups, 72 critical, 501 rows, 20 categories and 334 expected production pages. The four frontend prompts pass evidence retrieval. The 137 original regression and acceptance cases, 1,526 development cases and 400 internally authored holdout cases total 2,063 queries. Holdout has 200 paired scenarios, including 150 answerable and 50 unsupported or ambiguous per language. Preserve [historical results](eval/reports/retrieval.json).

| Complete evidence within six results | English | Vietnamese | German offline |
|---|---:|---:|---:|
| General | 11/14 | 24/31 | 6/10 |
| Acceptance | 18/18 | 18/18 | 14/18 |
| Development | 513/600 | 430/600 | 127/176 |
| Stress subset | 18/20 | 19/20 | — |
| Holdout | 101/150 | 90/150 | — |
| Holdout Wilson 95% interval | 59.5–74.3% | 52.0–67.5% | — |

| Current internal holdout | EN | VI | Minimum at current denominators, per language |
|---|---:|---:|---:|
| Complete at six | 101 | 90 | 143/150 |
| Any support at six | 137 | 128 | 149/150 |
| Critical complete at six | 66 | 66 | 93/93 |
| Multiple documents complete at six | 58 | 47 | 91/101 |
| Single fact correct first | 30 | 22 | 45/49 |
| Correct routing | 199 | 200 | 198/200 |

Of 49 English misses, 36 have partial evidence and 13 have none. Of 60 Vietnamese misses, 38 have partial evidence and 22 have none. Both languages retrieve complete single-fact evidence in 43/49 at six. Paired questions explain the entire eleven-case difference in full retrieval. Do not call this a longitudinal regression without using identical questions, evidence, workbook versions and ranker hashes. Twenty permutations changed success on eleven critical cases. Maximum drift was 1.02, 0.50 and 2.94 percentage points for EN, VI and DE respectively.

## High-priority findings

1. I changed the English Digital TestAS core weight from 40% to 90% in group 045 and the component floor from 50 to 49 in 046 separately in memory. Both returned an empty strict issue set. Only 15/167 groups, including 12/72 critical groups, have even one claim with a claim_id. The numerical index skips unidentified claims. Complete review fields cannot establish that each figure has been validated.
2. [VGU 2026 admissions, method 1, scoring and selection](https://tuyensinh.vgu.edu.vn/nhaphoc-1) confirms 40% core and 60% specialist weighting and a minimum of 50 on each digital component. Group 046 refers generally to other requirements. Make the applicable English requirement, program cutoff and three-subject threshold explicit. For candidates taking the applicable graduation exam from 2026 the minimum is 15/30 including mathematics and literature, with exceptions for special graduation approval and international high-school graduates. Preserve the distinction between a floor and selection. Document ranking and tie-breaks separately. Keep supplementary M4 apart.
3. [VGU supplementary notice, section 7](https://vgu.edu.vn/documents/14921/13513260/20260822_Thong%2Bbao%2BTSDH%2BPT%2B2%2B3%2B4%2B5-dot%2Bbo%2Bsung%2Bnam%2B2026_VN_ENG.pdf/a972594b-9958-417d-bb89-99ba8ffe350e#page=11) corroborates the two 2026 CSE semester amounts, VND 43,700,000 and 65,550,000. Retain those values. Reconcile the differing income labels in the notice and schedule against the applicable Finance country list before deciding an individual case. Test the list and German partner route independently. Keep fee refunds specific to the applicable charge and notice.
4. Group 147 appends Decision 53, Germany funding and Full Merit conditions to Decision 213. Group 098 appends older fee guidance to Decision 508. These are visible to the model. Separate current rules from archived comparisons, with a clear transition year. Reopen the signed decisions and annexes from the [manual review register](eval/reports/manual_source_checks.json) before altering those claims. Verify renewal, coverage, deposits and exclusions separately.
5. The [Examination Office notice](https://moodle.vgu.edu.vn/course/index.php?categoryid=288) supports a referral for transcripts, language confirmation and academic completion statements. Verify the linked instructions before adding processing times, fees or steps. The checks in this plan are targeted. The previous 50-URL audit and 167 ledger entries remain historical evidence, with no dates refreshed by this review.
6. Whole answers account for 1,420/1,476 development and 458/508 holdout gold spans. No holdout row has a populated hard-negative list. Zero recorded misleading first results is therefore inconclusive. All 100 unsupported holdout queries received results. Only real generated responses can establish whether the bot refuses correctly.

## Implementation order and exit conditions

### 1. Protect evidence and repair validation first

* Freeze workbook, fixture, page-builder, router, ranker, prompt and audit hashes with the baseline case IDs. Record the local date, environment and commands. Keep past measurements immutable. Stage experiments in memory and write reports outside curated.
* In quality.py and validate.py require every material claim to have a stable identity, subject, predicate, population, method, round, intake or edition, operator, normalized value, unit, period, document URL and locator as applicable. Reuse the identity across translations and summaries. Check each answer's actual text against its facts. Index equivalent scope tuples independently of ID to catch conflicting duplicate IDs or aliases. Validate nonnumeric conditions, exceptions and exclusions through localized evidence spans and reviewed flags.
* Add isolated tests for both observed escapes, swapped component weights, missing exceptions, strict GPA equality, a changed medical deadline, fees and periods, credit prerequisites, office numbers, historical scope, mixed cohorts, stale reviews, broken anchors, malformed cells, leakage and missing languages. Recompute estimates from cited inputs and check the displayed result. Require each corrupt fixture to fail its intended rule and an equivalent localized control to pass. Run tests inside the release workflow.
* Make check_release.py reject mismatched ledger, workbook, claim and source hashes, missing group IDs, incomplete manual reviews and unresolved critical warnings. Award credit for validated claims and reviews. Remove automatic structural points if ingestion fails. Keep the old rubric output alongside a versioned revised score.

Exit when every defined mutation is caught, valid controls pass, and an incomplete claim inventory blocks release. Migrate content in the following step before requiring a green corpus.

### 2. Reverify and edit the serving workbook

I can perform the first review and a separate multilingual second pass. Start with the 72 critical groups, then the other 95. Reuse document inspections by edition. For each group compare all three questions and answers to the cited paragraphs, tables, exceptions and later amendments. Prefer governing decisions over summaries. Try official language variants, linked PDFs, page images and rendered pages for missing text. Preserve failed attempts. If evidence runs out, remove unsupported precision and give a supported referral or retire the claim with an ID migration and abstention case.

| Batch | First records | Work to complete |
|---|---|---|
| Admissions | 041–056, 142, 146, 160, 163–165 | Resolve M1 versus M4, thresholds versus selection, exemptions, application documents and deadlines. Add 49/50, 50/50, 14.99/15, exemption and tie cases. |
| Money | 057–068, 117–120, 145, 147, 157–158 | Reconcile national categories, semester assumptions, partner charges, extension process and exact renewal operators. Keep 157 free of a single-year label. |
| Academic decisions | 004, 039–040, 055, 086–087, 121–129, 152, 166–167 | Build a cohort-to-regulation table for FY, retakes, illness, withdrawal, internship, thesis and graduation. Trace each deadline to its trigger, unit and exception. |
| Services and mobility | 069–078, 095–100, 130–140, 149, 153–156, 159–162 | Separate funding, recognition and award conditions. Verify housing, library conflict, portals, student documents, transport and contacts. Add live availability and personal outcome refusal cases. |
| Remaining groups | Ledger set difference | Review all curriculum, laboratory, career and overview answers. Remove unsupported guarantees, old marketing claims and duplicated advice. |

Use the spreadsheet skill for implementation. Inspect the resulting XLSX independently, compare IDs and served excerpts, and confirm the production loader emits exactly twice the group count. Record every correction, retained conflict, real inspection date, locator and second-pass result in source_review.json. A Codex second pass remains internal. Schedule active deadlines within 7 days, fees and scholarships 30, services 60, academic rules 90 and stable or historical facts 180. Treat an unknown active-window end conservatively. Audit every required passage per document, including secondary sources. Separate navigation edits from changed evidence and require a new review on material changes.

Exit when every group is accounted for, every supported assertion has reproducible evidence and no critical exception, translation or applicability question is silently unresolved. Publish a gap list with one of direct answer, clarification, referral or abstention for each need.

### 3. Repair measurement before optimizing

* Preserve the original 2,063 queries and scores. Version changed expectations and explain every span migration in benchmark_changes.md. Keep original spans against the frozen baseline. Use exact localized snippets from the correct returned document and excerpt for each required claim. Accept alternative documents only when they support the same scoped fact. Require all necessary claims.
* Reassess apparent double requirements in internal2_admission_21, internal2_academic_28 and internal2_campus_43. Check whether 150, 152 or 161 already supplies both pieces in the returned excerpt. Record adjudications before measuring any improvement. Replace lost genuinely multi-document coverage with new cases in the next benchmark. Report old and revised scoring on unchanged content first.
* Annotate plausible distractors for critical cases, including wrong intake, admission round, expired rule, fee category and unavailable personal outcomes. Review unannotated top results separately. Count dedicated targets only. Check accent-folded exact duplicates and separately flag high token or character similarity across and within splits and against titles. Track unique scenarios and reviewed exceptions.
* For G groups and C critical groups retain at least 2G dedicated positive cases per EN and VI, G in DE, plus 3C boundary, 50 genuine cross-document and 75 unsupported cases per serving language. Keep all frontend and stress checks. Verify meaningful boundaries manually. Freeze a fresh independent evaluation before final measurement since the internal holdout has been inspected. Require 150 answerable and 50 unsupported per language, at least 60 and 25 critical respectively. Keep internally authored results labeled as such.

### 4. Improve Vietnamese and English retrieval in controlled batches

Use only development and regression cases to tune. Save each miss with route, per-claim rank, excerpt, score, tie margin and competitors. Split wrong routing, no document, rank below six, cutoff tie, clipped qualifier and defective rubric. Replay previous versus candidate content with identical code and scoring. Report fixed and newly lost IDs separately.

* Begin Vietnamese development with 061 (six missing references) and 037, 043, 051, 038, 041 and 044 (five each). Test clear terms for full-course costs, study phases, application portal, entry IELTS, placement and subject modules. In English start with 051 and 086. Move distinguishing terms into natural student questions and put conditions early in answers.
* Next test multi-part needs such as component floors and weighted selection, fee category and intake, module withdrawal and examination registration. Add a synthesis only if it serves a coherent need and each statement is sourced. Do not copy benchmark wording, add keyword lists or rely on row order.
* Run top 1/3/6, frontend, stress, regression and development after each batch. Use seeds 0–19, retain no unexplained critical regression and log all tradeoffs. Freeze the workbook before evaluating the next holdout. If evidence is available but consistently outranked, document reproducible examples and the remaining application limit. Do not modify the ranker, prompt or route.

Exit requires the original per-language thresholds, using actual denominators. EN and VI require 95% full, 99% any, 100% critical, 90% single first and multi, 99% routing. DE offline requires 90%, 95%, 95%, 85% and 80% respectively with no routing target. Require zero misleading critical first results, zero critical order-dependent successes and at most two percentage points of drift. Publish counts, Wilson intervals, failing IDs and category breakdowns per suite. Keep unmeasured checks visible.

### 5. Prove live behavior and decide release

* Before the first live request verify that a configured model is available, identify the actual provider and model from runtime configuration and verify the served index against a fresh in-memory build. Compare ordered title, language, URL and content hashes. Reject stale indices and unverified model labels. Use the existing local application and a disposable index under data if supported. Do not change settings or credentials.
* Extend evaluate_answers.py to capture attempts, latency, failures, answers, citations and exact returned evidence. Run all current holdout cases with three attempts per critical case (912 requests for the current mix), plus critical acceptance and representative development cases. Recalculate counts for a replacement benchmark. Validate contact details, dates, numbers, units, scope, operators, language and citation support. Grade exceptions, omissions, unsupported promises and refusal versus clarification separately. Route ambiguous and critical failures for independent adjudication.
* Require per-language correctness ≥98%, critical correctness 100%, completeness ≥95%, citation precision ≥98%, correct refusal or clarification ≥98% and zero fabricated critical values, wrong critical cohorts or unsupported private claims. Failed or missing attempts block certification. Preserve raw evidence locally without credentials or student data.
* Obtain independent, hash-bound review of all critical translations and benchmark questions, rubrics and resolutions. A reviewer name alone is insufficient. If a model or independent reviewer is unavailable, continue every offline step and record F or G as pending. I can perform research, editing, testing and internal grading. I cannot attest to independence from my own work.
* Rerun strict checks, unit tests, online audit, all suites, permutations and release with capture and grades. Publish updated data card, maintenance instructions, changelog, source ledger, coverage, retrieval and release reports. Require A–G and exit 0 before production. Preserve the previous known version for rollback via Git. Rebuild the disposable index through the existing deployment process after promotion or rollback. No additional serving dataset or mandatory application-code change is proposed.

## Reproduction from repository root

Run with the project's Python dependencies installed. Write candidate outputs under data/eval/reports and preserve the historical baseline. The online audit and live evaluation are distinct from deterministic offline checks.

```bash
python -B data/validate.py --strict
python -B -m unittest discover -s data/tests
python -B data/evaluate.py --all --json
python -B data/audit_sources.py --output data/eval/reports/source_audit.json
python -B data/check_release.py --output data/eval/reports/release.json
```

For live evaluation use the actual local URL and model with the runner's holdout option. Supply the resulting capture and reviewed grades to check_release.py with `--capture` and `--grades`. An offline release run alone cannot authorize production.
