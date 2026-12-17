# Backend Retrieval Ceiling & BM25 Upgrade Memo (Phases 4 & E)

**Date:** 2026-12-16  
**Scope:** Offline retrieval ceiling audit comparing production `backend/search.py` (`main` / `codex/data`) across Phase 4 (`513` rows / `171` groups) and Phase E (`543` rows / `181` groups, workbook `sha256`: `8e00c36b72238d84b9104452efb01d9cd0b1a852972a5b101b3b945d5aa4b607`) on `development.jsonl`, `eval.jsonl`, and `acceptance.jsonl`.  
**Integrity Note:** Zero edits were made outside `data/`, all `513` existing `answer` bodies on `cse_001`–`cse_171` remain 100% byte-for-byte identical to `HEAD`, and `data/eval/holdout_internal_v2.jsonl` was never read, inspected, or tuned against. Pre-Phase-4 internal holdout BM25 figures cited in §3 are reproduced strictly with attribution from the audited pre-Phase-4 evaluation (`dataset_evaluation.md` §2.4).

---

## 0. Phase E Title-Only Retrieval & Stability Gains (`543` Rows / `181` Groups, Unchanged `backend/search.py`)

Applying `32` surgical title-only (`question` cell) edits to existing rows under unchanged `backend/search.py` — with **zero** `answer` body changes — eliminated all `14` `critical_order_sensitive_cases` (`11` pre-Phase-D + `3` Phase-D cases), drove German 20-seed permutation drift to `0.0000`, achieved `retrieval_targets_met == True` for `de`, `en`, and `vi`, and raised `rubric_evidence_score` from `73.0` to `76.0` (`stability: 0.0 -> 3.0`):

| Suite & Metric | Pre-Phase-E (Post-Phase-D) | Post-Phase-E | Delta |
|---|---:|---:|---:|
| `acceptance` DE `full@6` (`critical_full@6`) | 17/20 (85.0%) (`10/12`) | **20/20 (100.0%) (`12/12`)** | **+15.0 pp (+2)** |
| `acceptance` DE `single_fact@1` | 10/14 (71.4%) | **14/14 (100.0%)** | **+28.6 pp (+4)** |
| `acceptance` EN `full@6` / `single_fact@1` | 20/20 (100.0%) / 13/14 (92.9%) | **20/20 (100.0%) / 13/14 (92.9%)** | Preserved |
| `acceptance` VI `full@6` / `single_fact@1` | 20/20 (100.0%) / 13/14 (92.9%) | **20/20 (100.0%) / 13/14 (92.9%)** | Preserved |
| `retrieval_targets_met` (`de` / `en` / `vi`) | `False` / `True` / `True` | **`True` / `True` / `True`** | **`de: True`** |
| `eval` DE `full@6` / `single_fact@1` | 10/12 (83.3%) / 7/10 (70.0%) | **10/12 (83.3%) / 7/10 (70.0%)** | Preserved |
| `eval` EN `full@6` / VI `full@6` | 16/18 / 30/35 | **16/18 / 30/35** | Preserved |
| `development` DE `full@6` (`sf@1`) | 151/201 (75.1%) (`110/193`) | **159/201 (79.1%) (`113/193`)** | **+4.0 pp (+8)** |
| `development` EN `full@6` (`sf@1`) | 616/662 (93.1%) | **618/662 (93.4%) (`437/593`)** | **+2 cases** |
| `development` VI `full@6` (`sf@1`) | 551/662 (83.2%) | **555/662 (83.8%) (`362/593`)** | **+4 cases** |
| `answerable_critical_negative_at_1` (all suites) | 0 (DE, EN, VI) | **0 (DE, EN, VI)** | Preserved |
| `permutation_max_full_rate_drift` (`de` / `en` / `vi`) | `0.021459` (5/233) / `0.008571` / `0.008368` | **`0.000000` (0/233) / `0.007143` / `0.005579`** | **DE `<= 0.02` (`-0.0215`)** |
| `critical_order_sensitive_cases` (20-seed bidirectional) | 14 (11 baseline + 3 Phase-D) | **`0` (`[]`)** | **-14 (`[]`)** |
| Cross-year SAT & cutoff retrieval (`eval` / `acceptance` / `dev cse_172..176`) | 6/6 / 6/6 / 55/55 | **6/6 / 6/6 / 55/55 (100.0%)** | Preserved |
| 4 Streamlit Starter Prompts (`frontend/src/app.py:12-17`) | 4/4 (`cse_147` `#1`) | **4/4 (`cse_147` `#1`)** | Preserved |
| `benchmark_overlaps` | `[]` | **`[]`** | Clean |
| `rubric_components['stability']` / `rubric_evidence_score` | `0.0` / `73.0` | **`3.0` / `76.0`** | **+3.0** |

*Note on remaining lexical ceiling:* While Phase E title alignment eliminates all `critical_order_sensitive_cases` and achieves `100%` DE/EN/VI `acceptance` recall (`20/20`), `development` (`79.1%` DE, `83.8%` VI) and `eval` (`83.3%` DE, `88.9%` EN, `85.7%` VI) remain bounded by the unweighted overlap + missing non-EN stopwords + missing IDF ranker defects in `backend/search.py` documented in §§2–5 below.

---

## 1. Phase 4 Data-Only Retrieval Gains (Under Unchanged `backend/search.py`)

Adding 4 claim-linked trilingual `corpus_section` workflow synthesis guides (`cse_168`–`cse_171`), resolving all `answerable_critical_negative_at_1` confusions (`79 -> 0` on `development`, `0` on `acceptance` and `eval`), strengthening `cse_142`–`cse_152`, and aligning natural student phrasing yielded substantial gains even under the unchanged production ranker:

| Suite & Metric | Pre-Phase-4 (M3) | Post-Phase-4 (M4) | Delta |
|---|---:|---:|---:|
| `development` EN `full@6` | 532/614 (86.6%) | **578/622 (92.9%)** | **+6.3 pp** |
| `development` VI `full@6` | 452/614 (73.6%) | **517/622 (83.1%)** | **+9.5 pp** |
| `development` DE `full@6` | 136/187 (72.7%) | **145/191 (75.9%)** | **+3.2 pp** |
| `development` EN `single_fact@1` | 336/558 (60.2%) | **409/558 (73.3%)** | **+13.1 pp** |
| `development` VI `single_fact@1` | 255/558 (45.7%) | **334/558 (59.9%)** | **+14.2 pp** |
| `development` `multi_doc` (EN / VI) | 40/50 / 33/50 | **45/50 / 35/50** | **+5 / +2** |
| `development` `answerable_critical_negative_at_1` | 79 (42 EN, 29 VI, 8 DE) | **0** (0 EN, 0 VI, 0 DE) | **-79** |
| `eval` EN `full@6` | 11/14 (78.6%) | **12/14 (85.7%)** | **+7.1 pp** |
| `eval` VI `full@6` | 23/31 (74.2%) | **26/31 (83.9%)** | **+9.7 pp** |
| `eval` DE `full@6` | 6/10 (60.0%) | **8/10 (80.0%)** | **+20.0 pp** |
| `acceptance` DE `full@6` (`multi_doc[de]`) | 14/18 (4/7) | **15/18 (5/7)** | **+5.6 pp (+1)** |
| `critical_order_sensitive_cases` (20-seed bidirectional) | 15 | **11** | **-4** |
| 4 Streamlit Starter Prompts (`frontend/src/app.py:12-17`) | 4/4 at #1 or tied-#1/#2 | **4/4 at #1 or tied-#1/#2** | Preserved |

---

## 2. Post-Phase-4 Comparison: `backend/search.py` vs Textbook BM25

Replaying `backend/search.py` against a standard BM25 baseline (`title*2 + text`, `k1=1.5`, `b=0.75`, using `backend/search.py`'s existing `_fold` + `TOKEN_RE` tokenization) on the **same Phase 4 workbook**:

| Suite | Lang | `backend/search.py` `full@6` | Textbook BM25 `full@6` | BM25 Delta | `backend/search.py` `sf@1` | BM25 `sf@1` | `backend/search.py` Rank-6 Ties | BM25 Rank-6 Ties |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `development` | `en` | 578/622 (92.9%) | **588/622 (94.5%)** | +1.6 pp | 409/558 (73.3%) | **422/558 (75.6%)** | **335/622 (53.9%)** | **1/622 (0.2%)** |
| `development` | `vi` | 517/622 (83.1%) | **587/622 (94.4%)** | **+11.3 pp** | 334/558 (59.9%) | **445/558 (79.7%)** (+19.8 pp) | **178/622 (28.6%)** | **0/622 (0.0%)** |
| `development` | `de` | 145/191 (75.9%) | **171/191 (89.5%)** | **+13.6 pp** | 97/183 (53.0%) | **128/183 (69.9%)** (+16.9 pp) | **120/191 (62.8%)** | **0/191 (0.0%)** |
| `eval` | `en` | 12/14 (85.7%) | 12/14 (85.7%) | +0.0 pp | 9/11 (81.8%) | **10/11 (90.9%)** | **4/14 (28.6%)** | **0/14 (0.0%)** |
| `eval` | `vi` | 26/31 (83.9%) | **27/31 (87.1%)** | +3.2 pp | 18/26 (69.2%) | **19/26 (73.1%)** | **6/31 (19.4%)** | **0/31 (0.0%)** |
| `eval` | `de` | 8/10 (80.0%) | **9/10 (90.0%)** | +10.0 pp | 7/9 (77.8%) | **8/9 (88.9%)** | **6/10 (60.0%)** | **0/10 (0.0%)** |
| `acceptance` | `en` | **18/18 (100.0%)** | 17/18 (94.4%) | -5.6 pp | **12/12 (100.0%)** | 11/12 (91.7%) | **4/18 (22.2%)** | **0/18 (0.0%)** |
| `acceptance` | `vi` | **18/18 (100.0%)** | **18/18 (100.0%)** | +0.0 pp | 11/12 (91.7%) | 11/12 (91.7%) | **2/18 (11.1%)** | **0/18 (0.0%)** |
| `acceptance` | `de` | 15/18 (83.3%) | **18/18 (100.0%)** | **+16.7 pp** | 8/12 (66.7%) | **9/12 (75.0%)** | **9/18 (50.0%)** | **0/18 (0.0%)** |

Also on `development` `multi_doc@6`, BM25 improves VI from **35/50 (70.0%)** to **44/50 (88.0%)** (+18.0 pp), and raises `development` VI `critical_full@6` from **358/408 (87.7%)** to **397/408 (97.3%)**.

---

## 3. Pre-Phase-4 Audited Holdout Reference (`dataset_evaluation.md` §2.4)

As documented in the audited pre-Phase-4 evaluation (`dataset_evaluation.md` §2.4, reproduced without reading or tuning on `holdout_internal_v2.jsonl`), the same structural ranker ceiling appeared on the pre-Phase-4 400-case holdout:

- Holdout EN `full@6`: `104/150 (69.3%)` (`backend/search.py`) vs `122/150 (81.3%)` (BM25, **+12.0 pp**)
- Holdout VI `full@6`: `90/150 (60.0%)` (`backend/search.py`) vs `113/150 (75.3%)` (BM25, **+15.3 pp**)
- Holdout EN `single_fact@1`: `31/49 (63.3%)` (`backend/search.py`) vs `43/49 (87.8%)` (BM25, **+24.5 pp**)
- Holdout VI `single_fact@1`: `22/49 (44.9%)` (`backend/search.py`) vs `40/49 (81.6%)` (BM25, **+36.7 pp**)

---

## 4. Reproducible Residual Ranker-Bound Defects in `backend/search.py`

1. **High Rank-6 Tie Rates Driving Page-Order Sensitivity:**  
   Because `backend/search.py:136-141` sums unweighted token matches (`overlap / sqrt(N) + title_matches * 1.5`) without IDF or document-length normalization, exact ties at the `limit=6` cutoff occur on **53.9% EN / 28.6% VI / 62.8% DE** of `development` queries and **50.0% DE** of `acceptance` queries (vs **0.0–0.2%** under BM25).  
   *Reproducible example:* `p6_boundary_040_3_vi` (`"Có thể biết chứng chỉ nộp trễ một ngày có được nhận nếu chưa rõ hạn của khóa không?"`) ties `cse_040_deadline_vi`, `cse_151_application_steps_vi`, and `cse_158_tuition_payment_frequency_vi` at **`8.3570`** across ranks `#6`–`#8`, making pass/fail purely dependent on workbook row order. Similarly, `p5_boundary_052_3_en` ties 6 pages (`#3`–`#8`) at **`3.9487`**.

2. **Missing Vietnamese & German Stopwords (`backend/search.py:11-16`):**  
   `STOP_WORDS` contains 32 English function words and **0** Vietnamese or German words. Every occurrence of `"có"`, `"không"`, `"là"`, `"cho"`, `"của"`, `"được"`, `"để"`, `"nào"`, `"tại"`, `"trong"`, `"về"`, `"der"`, `"die"`, `"das"`, `"für"`, `"mit"`, `"wie"`, `"welche"`, `"im"` receives full `+1.5` title match weight (`title_matches * 1.5`).  
   *Reproducible examples solved by BM25 IDF:*
   - `acc_it_routing_de` (`"an welche mail geht ein it ticket für vgu studis"`): `cse_130_helpdesk_request_de` is crowded out of top-6 by 4-way ties at `6.0607` (`#5`–`#8`) matching `"für"`, `"vgu"`, `"welche"`; BM25 solves it (`18/18` DE acceptance).
   - `q_form_08` (`"Welche Kernfächer werden im 2. Studienjahr der Informatik unterrichtet?"`): `cse_141_curriculum_overview_de` loses to a 5-way tie at `5.5000` (`#4`–`#8`); BM25 solves it.
   - `q_library_hours_de` (`"wann macht die bib samstags zu, ich sehe zwei verschiedene uhrzeiten"`): `cse_161_library_hours_de` loses to a 6-way tie at `3.9045` (`#3`–`#8`) driven by `"die"`, `"zu"`, `"zwei"`; BM25 solves it.
   - `acc_digital_parts_de` & `acc_english_routes_de`: both fail under `backend/search.py` due to function-word/title collisions and are solved by BM25.

3. **Missing IDF Weighting:**  
   Domain boilerplate tokens (`"vgu"`, `"cse"`, `"2026"`, `"tuyển"`, `"sinh"`, `"học"`, `"phí"`, `"program"`) contribute the exact same `+1.5` title weight as rare discriminative tokens (`"ict"`, `"kernfächer"`, `"retake"`, `"7480101"`, `"bib"`, `"ticket"`).  
   *Reproducible examples solved by BM25:* `q_neg_01` (`cse_142` pushed to `#7` at `11.0447` behind 6 rows sharing `"2026"`, `"IELTS"`, `"không"`), `q_noisy_03` (`cse_142` at `#7` behind 6 rows sharing `"2026"`, `"cse"`, `"thi"`), and `q_cross_05` (`cse_152` pushed to `#9+` by 6 single-fact tuition rows sharing `"2026"`, `"cse"`, `"fee"`).

4. **Remaining Lexical / Out-of-Scope Misses Outside BM25:**  
   Even with BM25, a few `eval` queries remain lexical-normalization or phrasing mismatches (e.g., `q_noisy_09`: unaccented slang `"job"`/`"ad"` vs `"nghề nghiệp"`; `q_cross_04`: multi-domain `"CSE học bao lâu"` + `"phí KTX 2024–2025"`). And for unanswerable queries (`q_unans_04`, `acc_future_*`, `acc_private_*`, `acc_available_bed_vi`), `backend/search.py` still returns 6 results whenever any token overlaps, requiring LLM-layer refusal / score-threshold gating (Gate F).

---

## 5. Concrete Recommendations for Future Backend PR (`backend/search.py`)

1. **Adopt IDF-weighted BM25 (`k1=1.5`, `b=0.75`, field-weighted `title*2 + text`) with a deterministic tie-breaker** (`(-score, page.title)`), eliminating rank-6 tie instability and closing the `+11.3 pp` VI / `+13.6 pp` DE `development` and `+16.7 pp` DE `acceptance` gaps.
2. **Add Vietnamese and German stopword sets** to `STOP_WORDS` (`backend/search.py:11-16`)—with the guard that stopwords are filtered only when non-stopword query tokens remain, preserving short queries.
3. **Extend `QUERY_SYNONYMS` and basic plural folding** (`module`/`modules`, `exam`/`exams`, `bib`/`bibliothek`/`thư viện`, `hp`/`học phí`, `thpt`/graduation exam, `ielts`/`etest`) to handle student shorthand and singular/plural variants cleanly without inflating workbook titles.
4. **Enforce refusal/abstention for out-of-corpus and future-cohort queries at the LLM/gating layer (Gate F)** rather than relying on lexical retrieval to return zero pages.
