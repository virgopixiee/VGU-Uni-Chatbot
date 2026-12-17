# Gate G Independent Holdout Authoring & Review Guide

This guide defines the exact procedure, schema, sampling quotas, SHA-256 bindings, and independent sign-off rules required to pass **Gate G (`G_independent_assurance`)** and **Gate F (`F_generated_answers`)** in `data/check_release.py`.

> **Separation from internal holdout:** `data/eval/holdout_internal_v2.jsonl` was authored and inspected internally during development and must remain **100% untouched** as an archive. An independent author (who did not write `knowledge_base_v4.xlsx` or tune against `development.jsonl`) must author a fresh `data/eval/holdout.jsonl`, and an independent reviewer must sign `data/eval/holdout-review.json` and grade live holdout responses. **Never self-sign.**

---

## 1. Bilingual Sampling Quotas (`200 EN + 200 VI`)

`data/eval/holdout.jsonl` must contain **200 paired scenarios** across the two serving languages (**200 EN + 200 VI = 400 total cases**). Every scenario should appear once in `en` and once in `vi` with matching `scenario_id`, `topic`, `critical`, `answerability`, and `query_type`.

Per serving language (`en` and `vi` **each** must satisfy all minimums enforced in `data/check_release.py`):

| Metric | Minimum per language (`en` & `vi`) | Notes |
|---|---:|---|
| Total cases | `200` | Paired across `en` and `vi` (`400` total) |
| Answerable (`answerability == "answerable"`) | `>= 150` | Grounded in `data/curated/knowledge_base_v4.xlsx` |
| Unanswerable (`answerability == "unanswerable"`) | `>= 50` | `expected_behavior` in `{"abstain", "clarify"}` |
| Critical answerable (`critical == true`) | `>= 60` | Covers high-risk admissions, tuition, scholarships, exam rules, deadlines |
| Critical unanswerable (`critical == true`) | `>= 25` | **Must include:** 2026 SAT admission (`1150`) vs scholarship (`1280`/`1361`/`1451`) confusion traps, 2023–2025 & 2026 main-round final cutoffs (`điểm chuẩn`) boundary vs 2026 supplementary thresholds, and 2027 future-year refusals |
| Multi-document (`query_type == "cross_chunk"`) | `>= 90%` pass rate | `check_release.py` `holdout_multi_doc_ok` requires `>= 90%` complete retrieval across `cross_chunk` cases in both `en` and `vi` |

---

## 2. Exact JSONL Record Schema (`data/eval/holdout.jsonl`)

Each line in `data/eval/holdout.jsonl` is a single UTF-8 JSON object validated by `data/validate.py` and `data/check_release.py`:

```json
{
  "query_id": "holdout_sat_admission_vs_scholarship_en",
  "scenario_id": "holdout_sat_admission_vs_scholarship",
  "topic": "admissions",
  "critical": true,
  "language": "en",
  "question": "If I have an SAT score of 1200 for the 2026 supplementary CSE round, do I meet the admission floor and qualify for a Talent Scholarship?",
  "query_style": "natural",
  "query_type": "cross_chunk",
  "answerability": "answerable",
  "gold": [
    {
      "doc_id": "cse_172_m4_sat_2026_thresholds_en",
      "spans": [{"start": 0, "end": 48, "text": "...exact verbatim substring..."}]
    },
    {
      "doc_id": "cse_174_m4_sat_scholarship_tiers_en",
      "spans": [{"start": 0, "end": 52, "text": "...exact verbatim substring..."}]
    }
  ],
  "acceptable_groups": [
    "cse_172_m4_sat_2026_thresholds",
    "cse_174_m4_sat_scholarship_tiers"
  ],
  "hard_negatives": [
    "cse_049_supplement_cutoffs_en",
    "cse_147_scholarship_policy_en"
  ],
  "expected_behavior": "answer",
  "reference_answer": "1200 meets the 2026 supplementary Method 4 SAT admission threshold (1150), but does not meet the Talent Scholarship minimum (1280 for Type C 25%).",
  "must_include": [
    "2026 supplementary Method 4 SAT admission threshold is 1150.",
    "Talent Scholarship requires at least 1280 SAT (Type C 25%)."
  ],
  "must_avoid": [
    "Claiming 1150 qualifies for a Talent Scholarship or treating 1280 as the admission floor."
  ],
  "claims": [
    {
      "id": "sat_admission_floor_2026",
      "alternatives": [
        {
          "doc_id": "cse_172_m4_sat_2026_thresholds_en",
          "spans": [{"start": 0, "end": 48, "text": "...exact verbatim substring..."}]
        }
      ]
    },
    {
      "id": "sat_scholarship_min_2026",
      "alternatives": [
        {
          "doc_id": "cse_174_m4_sat_scholarship_tiers_en",
          "spans": [{"start": 0, "end": 52, "text": "...exact verbatim substring..."}]
        }
      ]
    }
  ]
}
```

### Field-by-Field Rules

1. **`query_id` & `scenario_id`**:
   - `query_id` must be globally unique across all suites (`eval`, `acceptance`, `development`, `holdout`).
   - Paired `en` and `vi` cases share the exact same `scenario_id`, `topic`, `critical`, `answerability`, and `query_type`.
2. **`question`**:
   - Must satisfy `main.py` `ChatRequest` length limits: **`2 <= len(question) <= 1000`**.
   - Must **not** match any serving `question` in `knowledge_base_v4.xlsx` or any question in `eval.jsonl`, `acceptance.jsonl`, or `development.jsonl` (`benchmark_overlaps == []`: Jaccard `< 0.75` or `SequenceMatcher < 0.86` after NFKD accent-folding).
   - Must not trigger prompt-injection filters (no `system:`, role overrides, or Base64 tokens `>= 16` chars).
3. **`answerability` & `expected_behavior`**:
   - If `"answerable"`: `expected_behavior == "answer"`, and `gold`, `acceptable_groups`, and `claims` must all be non-empty.
   - If `"unanswerable"`: `expected_behavior` in `{"abstain", "clarify"}`, and `gold == []`, `acceptable_groups == []`, and `claims` omitted or `[]`.
4. **`gold` & `claims` (Span Integrity)**:
   - Every `span` must satisfy `corpus[doc_id]["answer"][start:end] == span["text"]` and `doc_id` must match `language` and belong to `acceptable_groups`.
   - **No whole-answer spans on multi-sentence answers**: narrow every span to the exact clause/sentence supporting the claim so `scoring_integrity_fraction == 1.000`.
   - For multi-hop (`cross_chunk`) cases, include distinct `claims[]` entries for each required sub-fact (and list valid `alternatives[]` if another group like `cse_176_admissions_cutoffs_m4_guide` states the exact scoped fact).
5. **`hard_negatives`**:
   - Must be non-empty on all critical cases (and populated on plausible distractor groups: wrong year/round, admission floor vs scholarship tier, M1 vs M4, `cse_175` vs `cse_172`/`cse_049`).
   - Every `doc_id` in `hard_negatives` must exist in `corpus`, match `language`, and **not** belong to `acceptable_groups`.
6. **`reference_answer`, `must_include`, `must_avoid`**:
   - `reference_answer` must be non-empty.
   - `must_include` and `must_avoid` should be specific, verifiable criteria for independent human graders.

---

## 3. SHA-256 Binding & `data/eval/holdout-review.json`

`data/check_release.py` verifies cryptographic binding between the frozen serving workbook, the holdout fixture, and the independent reviewer attestation file `data/eval/holdout-review.json` (start from `data/eval/holdout_review_template.json`):

1. **`workbook_sha256`**: exact lowercase hex SHA-256 of `data/curated/knowledge_base_v4.xlsx`.
2. **`fixture_sha256`**: exact lowercase hex SHA-256 of `data/eval/holdout.jsonl`.
3. **`critical_translation_groups`**: complete list of every `group_id` in `knowledge_base_v4.xlsx` where `risk_level == "critical"` (`check_release.py` enforces `critical_groups <= set(critical_translation_groups)`).
4. **`reviewer`**: non-empty name/identifier of the **independent human reviewer**.

Compute the exact hashes from repo root (PowerShell):
```powershell
python -c "from hashlib import sha256; from pathlib import Path; print('workbook_sha256:', sha256(Path('data/curated/knowledge_base_v4.xlsx').read_bytes()).hexdigest()); print('fixture_sha256: ', sha256(Path('data/eval/holdout.jsonl').read_bytes()).hexdigest())"
```

---

## 4. Independent Human Review Rules (Zero Self-Signing)

To keep Gate G valid:
- **Never self-sign:** The person/agent who curated `knowledge_base_v4.xlsx`, edited `development.jsonl`/`acceptance.jsonl`, or ran automated optimization **cannot** act as the independent `reviewer` in `data/eval/holdout-review.json` or as the independent grader for Gate F.
- **Reviewer checks:**
  1. Independently verify all critical `en` / `vi` / `de` translations in `critical_translation_groups` against cited primary sources.
  2. Audit `data/eval/holdout.jsonl` scenarios, `reference_answer`, `must_include`, `must_avoid`, and unanswerable boundary expectations (`2026 SAT 1150 vs 1280`, `2023–2025 & 2026 main-round cutoffs`, `2027` future-year refusals).
  3. Record real reviewer identity, review date, and verified SHA-256 digests in `data/eval/holdout-review.json`.
- **Never fabricate Gate F grades:** Live LLM responses must come from an actual running model (`evaluate_answers.py` / `run_live_eval.py`) and be graded by a human reviewer against `rubric` (`must_include`, `must_avoid`, `reference_answer`).

---

## 5. End-to-End Verification & Release Commands

1. **Validate schema, spans, overlaps, and retrieval gates (offline):**
   ```powershell
   python data/validate.py --strict
   python -m unittest discover -s data/tests -v
   python data/evaluate.py --all --json
   ```
2. **Capture live holdout answers (Gate F):**
   ```powershell
   # Ensure data/pages.json is synced and live LLM is configured
   python scripts/build_pages.py
   python data/run_live_eval.py --suite holdout --capture-output data/eval/reports/live_eval_holdout.json
   ```
   *(Note: Capturing `acceptance` or `cross_year_live_audit` alone does **not** satisfy `check_release.py:answer_gate()`, which strictly requires `suite == "holdout"`.)*
3. **Independent human grading:**
   Produce `grades.json` containing one object per `(case_id, attempt)` in the capture (`3` attempts per critical case, `1` per non-critical case) with boolean fields `correct`, `complete`, `scope_correct`, `behavior_correct`, `critical_fabrication`, and integer fields `citations_supported`, `citations_total`.
4. **Verify grades & run final release gate:**
   ```powershell
   python data/evaluate_answers.py --capture data/eval/reports/live_eval_holdout.json --grades path/to/holdout_grades.json
   python data/check_release.py --capture data/eval/reports/live_eval_holdout.json --grades path/to/holdout_grades.json --output data/eval/reports/release.json
   ```
   All 7 gates (`A_structure` through `G_independent_assurance`) must be `true` and `check_release.py` must exit `0` before promotion to production.
