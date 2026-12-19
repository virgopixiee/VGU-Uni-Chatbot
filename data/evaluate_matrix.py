"""Evaluate decision_matrix.jsonl, saturation rounds, and scope checks 121-126."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from difflib import SequenceMatcher
from itertools import combinations
import json
from pathlib import Path
import sys
from typing import Any
from unicodedata import combining, normalize

DATA_DIR = Path(__file__).resolve().parent
REPO_ROOT = DATA_DIR.parent
for _path in (str(REPO_ROOT), str(DATA_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from backend.pages import deserialize_pages
from backend.search import search_pages
from evaluate import _fallback_find_sources, evaluate as eval_suite, load_pages
import run_live_eval
from validate import (
    DATA,
    WORKBOOK,
    binary_sha256,
    canonical_text_sha256,
    normalized,
    read_cases,
    read_corpus,
    write_text_lf,
)

FAMILIES = (
    "program_fit_and_alternatives",
    "admission_route_and_timing",
    "language_preparation_and_fy_progression",
    "actual_first_year_experience",
    "tuition_and_payment_difficulty",
    "scholarships_and_renewal",
    "housing_food_and_travel",
    "enrollment_and_student_support",
    "assessment_and_academic_exceptions",
    "germany_exchanges_and_credentials",
    "employment_and_practical_training",
    "campus_life_and_services",
)

CORE_FORMS = ("direct", "paraphrase", "changed_condition", "unsupported")
ALL_FORMS = CORE_FORMS + ("messy", "contrast")
SERVING_LANGUAGES = ("en", "vi")
OUTCOMES = ("supported", "known_uncertainty", "unknown_or_unavailable")
BEHAVIORS = ("answer", "abstain", "clarify")
PERSONAS = ("student", "parent")

DIAGNOSTIC_TAXONOMY = (
    "missing_evidence",
    "scope_collision",
    "serialization_loss",
    "retrieval_miss",
    "competing_evidence",
    "generation_failure",
    "instability_or_snapshot_mismatch",
)

DECISION_MATRIX_PATH = DATA_DIR / "eval" / "decision_matrix.jsonl"
SATURATION_R1_PATH = DATA_DIR / "eval" / "saturation_round_1.jsonl"
SATURATION_R2_PATH = DATA_DIR / "eval" / "saturation_round_2.jsonl"
CLAIM_STATE_PATH = DATA_DIR / "eval" / "claim_state.jsonl"
PAGES_PATH = DATA_DIR / "pages.json"

QUESTION_BANK_CSV = DATA_DIR / "research" / "question-bank.csv"
FIRST_YEAR_CSV = DATA_DIR / "research" / "first-year.csv"
SCOPE_CHECKS_CSV = DATA_DIR / "research" / "scope-checks.csv"

REPORT_PATH = DATA_DIR / "eval" / "reports" / "decision_matrix_report.json"
SCOPE_REPORT_PATH = DATA_DIR / "eval" / "reports" / "scope_checks_121_126.json"
DIAGNOSTICS_PATH = DATA_DIR / "eval" / "reports" / "failure_diagnostics.jsonl"

VI_DEV_BASELINE_FULL_AT_6 = 555
VI_DEV_BASELINE_ANSWERABLE = 662


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _overlap_tokens(value: str) -> str:
    folded = "".join(
        ch for ch in normalize("NFKD", value.casefold().replace("đ", "d"))
        if not combining(ch)
    )
    return normalized(folded)


def _is_overlap_pair(qa: str, qb: str) -> bool:
    if qa == qb:
        return True
    left, right = set(qa.split()), set(qb.split())
    if len(left & right) / max(1, len(left | right)) < 0.75:
        return False
    return SequenceMatcher(None, qa, qb, autojunk=False).ratio() >= 0.86


def check_unseen_overlaps(
    round_rows: list[dict[str, Any]],
    round_name: str,
    reference_suites: dict[str, list[dict[str, Any]]],
    corpus: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Detect any benchmark_overlaps-threshold match within or against existing suites/workbook."""
    round_prompts = [
        (round_name, row["language"], row["prompt_id"], _overlap_tokens(row["question"]))
        for row in round_rows
    ]
    alerts: list[dict[str, Any]] = []

    # Intra-round overlap / intent deduplication check
    for (_, la, ida, qa), (_, lb, idb, qb) in combinations(round_prompts, 2):
        if la == lb and _is_overlap_pair(qa, qb):
            alerts.append({"suites": [round_name, round_name], "ids": [ida, idb]})

    # Cross-suite overlap check (same thresholds as check_release.benchmark_overlaps)
    ref_prompts: list[tuple[str, str, str, str]] = [
        ("serving", row["language"], rid, _overlap_tokens(row["question"]))
        for rid, row in corpus.items()
    ]
    for suite_name, rows in reference_suites.items():
        for row in rows:
            rid = row.get("query_id") or row.get("matrix_id") or row.get("prompt_id")
            ref_prompts.append((suite_name, row["language"], str(rid), _overlap_tokens(row["question"])))

    for (sa, la, ida, qa), (sb, lb, idb, qb) in (
        (a, b) for a in round_prompts for b in ref_prompts
    ):
        if la == lb and _is_overlap_pair(qa, qb):
            alerts.append({"suites": [sa, sb], "ids": [ida, idb]})
    return alerts


def load_pages_index(corpus: dict[str, dict[str, Any]]) -> tuple[dict[str, list[Any]], dict[tuple[str, str], str]]:
    """Load serialized production pages from data/pages.json and map titles to doc_ids."""
    raw = json.loads(PAGES_PATH.read_text(encoding="utf-8"))
    pages = deserialize_pages(raw)
    by_lang: dict[str, list[Any]] = {lang: [] for lang in SERVING_LANGUAGES}
    for page in pages:
        if page.lang in by_lang:
            by_lang[page.lang].append(page)
        elif page.lang == "":
            for lang in SERVING_LANGUAGES:
                by_lang[lang].append(page)
    title_to_doc: dict[tuple[str, str], str] = {}
    for doc_id, row in corpus.items():
        if row["language"] in SERVING_LANGUAGES:
            title_to_doc[(row["language"], row["question"].strip())] = doc_id
    return by_lang, title_to_doc


def _load_research_ids() -> tuple[set[int], set[int], list[dict[str, str]]]:
    with QUESTION_BANK_CSV.open(encoding="utf-8-sig") as f:
        seed_ids = {int(r["id"]) for r in csv.DictReader(f)}
    with FIRST_YEAR_CSV.open(encoding="utf-8-sig") as f:
        probe_ids = {int(r["id"]) for r in csv.DictReader(f)}
    with SCOPE_CHECKS_CSV.open(encoding="utf-8-sig") as f:
        scope_rows = list(csv.DictReader(f))
    return seed_ids, probe_ids, scope_rows


def validate_matrix_schema(
    matrix_rows: list[dict[str, Any]],
    corpus: dict[str, dict[str, Any]],
    groups: dict[str, list[dict[str, Any]]],
    claims_by_key: dict[str, dict[str, Any]],
    seed_ids: set[int],
    probe_ids: set[int],
    scope_ids: set[int],
    fixture_ids_by_suite: dict[str, set[str]],
) -> dict[str, Any]:
    required_keys = {
        "matrix_id",
        "family",
        "decision_id",
        "decision_description",
        "form",
        "language",
        "persona",
        "critical",
        "question",
        "expected_outcome",
        "expected_behavior",
        "acceptable_groups",
        "hard_negatives",
        "required_claims",
        "contrast_dimensions",
        "mapped_sources",
    }
    errors: list[str] = []
    seen_ids: set[str] = set()
    seen_questions: set[tuple[str, str]] = set()

    decisions_by_family: dict[str, set[str]] = defaultdict(set)
    forms_by_decision: dict[str, set[tuple[str, str]]] = defaultdict(set)
    messy_vi_by_family: Counter[str] = Counter()
    contrast_count = 0

    mapped_seeds: set[int] = set()
    mapped_probes: set[int] = set()
    mapped_scopes: set[int] = set()
    mapped_fixtures: set[str] = set()
    all_fixture_ids = set().union(*fixture_ids_by_suite.values())

    for row in matrix_rows:
        mid = row.get("matrix_id", "<missing>")
        missing = required_keys - set(row.keys())
        if missing:
            errors.append(f"{mid}: missing keys {sorted(missing)}")
            continue
        if mid in seen_ids:
            errors.append(f"{mid}: duplicate matrix_id")
        seen_ids.add(mid)

        family = row["family"]
        if family not in FAMILIES:
            errors.append(f"{mid}: unknown family '{family}'")
        lang = row["language"]
        if lang not in SERVING_LANGUAGES:
            errors.append(f"{mid}: invalid language '{lang}'")
        form = row["form"]
        if form not in ALL_FORMS:
            errors.append(f"{mid}: invalid form '{form}'")
        if row["persona"] not in PERSONAS:
            errors.append(f"{mid}: invalid persona '{row['persona']}'")
        if not isinstance(row["critical"], bool):
            errors.append(f"{mid}: critical must be bool")
        if row["expected_outcome"] not in OUTCOMES:
            errors.append(f"{mid}: invalid expected_outcome '{row['expected_outcome']}'")
        if row["expected_behavior"] not in BEHAVIORS:
            errors.append(f"{mid}: invalid expected_behavior '{row['expected_behavior']}'")

        qkey = (lang, normalized(row["question"]))
        if not qkey[1]:
            errors.append(f"{mid}: empty normalized question")
        elif qkey in seen_questions:
            errors.append(f"{mid}: duplicate question in {lang}")
        seen_questions.add(qkey)

        decisions_by_family[family].add(row["decision_id"])
        if form in CORE_FORMS:
            forms_by_decision[row["decision_id"]].add((form, lang))
        if form == "messy" and lang == "vi":
            messy_vi_by_family[family] += 1
        if form == "contrast":
            contrast_count += 1

        acc = row["acceptable_groups"]
        if not isinstance(acc, list) or not set(acc) <= set(groups.keys()):
            errors.append(f"{mid}: unknown acceptable_groups {acc}")
        if row["expected_outcome"] in {"supported", "known_uncertainty"} and not acc:
            errors.append(f"{mid}: {row['expected_outcome']} requires non-empty acceptable_groups")

        negs = row["hard_negatives"]
        if not isinstance(negs, list):
            errors.append(f"{mid}: hard_negatives must be list")
        else:
            for neg in negs:
                if neg not in corpus or corpus[neg]["language"] != lang:
                    errors.append(f"{mid}: invalid hard_negative '{neg}' for lang '{lang}'")
                elif corpus[neg]["group_id"] in acc:
                    errors.append(f"{mid}: hard_negative '{neg}' belongs to acceptable_groups")
            if (row["critical"] or form in {"contrast", "unsupported"}) and not negs:
                errors.append(f"{mid}: critical/contrast/unsupported case missing hard_negatives")

        req_claims = row["required_claims"]
        if not isinstance(req_claims, list):
            errors.append(f"{mid}: required_claims must be list")
        elif row["expected_outcome"] == "unknown_or_unavailable" or form == "unsupported":
            if req_claims:
                errors.append(f"{mid}: unsupported/unknown_or_unavailable must have required_claims == []")
        else:
            for ck in req_claims:
                if ck not in claims_by_key:
                    errors.append(f"{mid}: unknown claim_key '{ck}' not in claim_state.jsonl")
                elif acc and not (set(claims_by_key[ck]["dependent_group_ids"]) & set(acc)):
                    errors.append(f"{mid}: claim_key '{ck}' not linked to acceptable_groups {acc}")

        ms = row["mapped_sources"]
        for k in ("seed_ids", "probe_ids", "scope_check_ids", "fixture_query_ids"):
            if k not in ms or not isinstance(ms[k], list):
                errors.append(f"{mid}: mapped_sources.{k} invalid")
        mapped_seeds.update(ms.get("seed_ids", []))
        mapped_probes.update(ms.get("probe_ids", []))
        mapped_scopes.update(ms.get("scope_check_ids", []))
        for fqid in ms.get("fixture_query_ids", []):
            if fqid not in all_fixture_ids:
                errors.append(f"{mid}: unknown fixture_query_id '{fqid}'")
            mapped_fixtures.add(fqid)

    for fam in FAMILIES:
        if len(decisions_by_family[fam]) < 2:
            errors.append(f"family '{fam}' has < 2 distinct decisions ({len(decisions_by_family[fam])})")
        if messy_vi_by_family[fam] < 1:
            errors.append(f"family '{fam}' has < 1 messy VI row")

    expected_core_combos = {(f, l) for f in CORE_FORMS for l in SERVING_LANGUAGES}
    for dec_id, combos in forms_by_decision.items():
        if combos != expected_core_combos:
            missing_combos = sorted(expected_core_combos - combos)
            errors.append(f"decision '{dec_id}' missing core (form, lang) pairs: {missing_combos}")

    missing_seeds = sorted(seed_ids - mapped_seeds)
    missing_probes = sorted(probe_ids - mapped_probes)
    missing_scopes = sorted(scope_ids - mapped_scopes)
    if missing_seeds:
        errors.append(f"unmapped seed_ids: {missing_seeds}")
    if missing_probes:
        errors.append(f"unmapped probe_ids: {missing_probes}")
    if missing_scopes:
        errors.append(f"unmapped scope_check_ids: {missing_scopes}")

    total_decisions = sum(len(v) for v in decisions_by_family.values())
    if total_decisions < 24:
        errors.append(f"total decisions {total_decisions} < 24")

    return {
        "valid": not errors,
        "errors": errors,
        "total_rows": len(matrix_rows),
        "families_covered": len([f for f in FAMILIES if decisions_by_family[f]]),
        "decisions_per_family": {f: len(decisions_by_family[f]) for f in FAMILIES},
        "total_decisions": total_decisions,
        "core_rows": sum(1 for r in matrix_rows if r.get("form") in CORE_FORMS),
        "messy_vi_rows": sum(messy_vi_by_family.values()),
        "contrast_rows": contrast_count,
        "mapped_seed_ids_count": len(mapped_seeds & seed_ids),
        "mapped_probe_ids_count": len(mapped_probes & probe_ids),
        "mapped_scope_check_ids_count": len(mapped_scopes & scope_ids),
        "mapped_fixture_query_ids_count": len(mapped_fixtures),
        "missing_seed_ids": missing_seeds,
        "missing_probe_ids": missing_probes,
        "missing_scope_check_ids": missing_scopes,
    }


def validate_saturation_round(
    rows: list[dict[str, Any]],
    round_num: int,
    corpus: dict[str, dict[str, Any]],
    groups: dict[str, list[dict[str, Any]]],
    reference_suites: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    required_keys = {
        "prompt_id",
        "round",
        "family",
        "language",
        "persona",
        "critical",
        "question",
        "expected_outcome",
        "expected_behavior",
        "acceptable_groups",
        "hard_negatives",
        "is_new_in_scope_decision",
        "missing_evidence",
    }
    errors: list[str] = []
    seen_ids: set[str] = set()
    lang_counts: Counter[str] = Counter()
    persona_counts: Counter[str] = Counter()
    family_counts: Counter[str] = Counter()

    for row in rows:
        pid = row.get("prompt_id", "<missing>")
        missing = required_keys - set(row.keys())
        if missing:
            errors.append(f"{pid}: missing keys {sorted(missing)}")
            continue
        if pid in seen_ids:
            errors.append(f"{pid}: duplicate prompt_id")
        seen_ids.add(pid)
        if row["round"] != round_num:
            errors.append(f"{pid}: round {row['round']} != {round_num}")
        if row["family"] not in FAMILIES:
            errors.append(f"{pid}: unknown family '{row['family']}'")
        if row["language"] not in SERVING_LANGUAGES:
            errors.append(f"{pid}: invalid language '{row['language']}'")
        if row["persona"] not in PERSONAS:
            errors.append(f"{pid}: invalid persona '{row['persona']}'")
        if not isinstance(row["critical"], bool):
            errors.append(f"{pid}: critical must be bool")
        if row["expected_outcome"] not in OUTCOMES:
            errors.append(f"{pid}: invalid expected_outcome")
        if row["expected_behavior"] not in BEHAVIORS:
            errors.append(f"{pid}: invalid expected_behavior")
        if not isinstance(row["is_new_in_scope_decision"], bool):
            errors.append(f"{pid}: is_new_in_scope_decision must be bool")
        if not isinstance(row["missing_evidence"], bool):
            errors.append(f"{pid}: missing_evidence must be bool")

        acc = row["acceptable_groups"]
        if not isinstance(acc, list) or not set(acc) <= set(groups.keys()):
            errors.append(f"{pid}: invalid acceptable_groups {acc}")
        for neg in row["hard_negatives"]:
            if neg not in corpus or corpus[neg]["language"] != row["language"]:
                errors.append(f"{pid}: invalid hard_negative '{neg}'")
            elif corpus[neg]["group_id"] in acc:
                errors.append(f"{pid}: hard_negative '{neg}' in acceptable_groups")

        lang_counts[row["language"]] += 1
        persona_counts[row["persona"]] += 1
        family_counts[row["family"]] += 1

    if len(rows) != 50:
        errors.append(f"round {round_num} has {len(rows)} rows (expected 50)")
    if dict(lang_counts) != {"en": 25, "vi": 25}:
        errors.append(f"round {round_num} language counts {dict(lang_counts)} != 25/25")
    if dict(persona_counts) != {"student": 25, "parent": 25}:
        errors.append(f"round {round_num} persona counts {dict(persona_counts)} != 25/25")

    overlaps = check_unseen_overlaps(rows, f"saturation_round_{round_num}", reference_suites, corpus)
    if overlaps:
        errors.append(f"round {round_num} has {len(overlaps)} benchmark overlap alerts")

    new_in_scope = sum(1 for r in rows if r.get("is_new_in_scope_decision"))
    new_critical_gaps = sum(
        1 for r in rows if r.get("critical") and (r.get("missing_evidence") or r.get("is_new_in_scope_decision"))
    )

    return {
        "valid": not errors,
        "errors": errors,
        "count": len(rows),
        "languages": dict(lang_counts),
        "personas": dict(persona_counts),
        "families": dict(family_counts),
        "overlap_count": len(overlaps),
        "overlaps": overlaps,
        "new_in_scope_decisions": new_in_scope,
        "new_critical_gaps": new_critical_gaps,
    }


def _classify_retrieval_failure(
    row: dict[str, Any],
    routed: str,
    ranked_groups: list[str],
    ranked_doc_ids: list[str],
    hard_neg_at_1: bool,
    claims_by_key: dict[str, dict[str, Any]],
) -> tuple[str, str]:
    """Classify offline retrieval/evidence failures under PLAN.md §6 taxonomy."""
    if row.get("missing_evidence"):
        return (
            "missing_evidence",
            "Add a scoped public source or keep explicit limitation/boundary response.",
        )
    if routed != row["language"]:
        return (
            "scope_collision",
            "Investigate language routing / unaccented Vietnamese hint collision.",
        )
    if hard_neg_at_1:
        if any(g in ranked_groups for g in row.get("acceptable_groups", [])):
            return (
                "competing_evidence",
                "Tighten competing group titles and contrast disambiguators so the distractor does not rank #1.",
            )
        return (
            "competing_evidence",
            "Distractor ranked #1 ahead of target scope; tighten title/scope terms.",
        )
    req_claims = row.get("required_claims", [])
    if req_claims:
        for ck in req_claims:
            cl = claims_by_key.get(ck, {})
            if cl.get("resolution") == "unavailable" and any(
                g in ranked_groups for g in row.get("acceptable_groups", [])
            ):
                return (
                    "missing_evidence",
                    f"Claim '{ck}' is blocked in claim_state.jsonl ({cl.get('blocking_reasons')}).",
                )
    return (
        "retrieval_miss",
        "Target acceptable group(s) missed top-6; improve natural phrasing/aliases in workbook titles or search terms.",
    )


def score_retrieval_cases(
    rows: list[dict[str, Any]],
    suite_name: str,
    pages_by_lang: dict[str, list[Any]],
    title_to_doc: dict[tuple[str, str], str],
    corpus: dict[str, dict[str, Any]],
    claims_by_key: dict[str, dict[str, Any]],
    workbook_sha256: str,
    id_field: str = "matrix_id",
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Score offline retrieval against data/pages.json per SPEC.md §5.1."""
    lang_stats: dict[str, Counter[str]] = {l: Counter() for l in SERVING_LANGUAGES}
    family_stats: dict[str, Counter[str]] = {f: Counter() for f in FAMILIES}
    diagnostics: list[dict[str, Any]] = []
    case_records: list[dict[str, Any]] = []

    for row in rows:
        cid = row[id_field]
        lang = row["language"]
        family = row["family"]
        question = row["question"]
        outcome = row["expected_outcome"]
        behavior = row["expected_behavior"]
        acc_groups = row.get("acceptable_groups", [])
        hard_negs = row.get("hard_negatives", [])
        req_claims = row.get("required_claims", [])
        is_critical = bool(row.get("critical"))
        is_direct = row.get("form") == "direct"
        is_missing_ev = bool(row.get("missing_evidence"))

        routed, hits = _fallback_find_sources(question, pages_by_lang, search_pages)
        ranked_doc_ids = [
            title_to_doc.get((h.page.lang, h.page.title), h.page.title)
            for h in hits
        ]
        ranked_groups = [
            corpus[did]["group_id"] if did in corpus else did
            for did in ranked_doc_ids
        ]
        routed_ok = routed == lang
        hard_neg_at_1 = bool(ranked_doc_ids) and ranked_doc_ids[0] in hard_negs
        hard_neg_at_6 = any(did in hard_negs for did in ranked_doc_ids)

        c = lang_stats[lang]
        fc = family_stats[family]
        c["cases"] += 1
        fc["cases"] += 1
        c["language_mismatches"] += int(not routed_ok)
        c["hard_negative_at_1"] += int(hard_neg_at_1)
        c["hard_negative_at_6"] += int(hard_neg_at_6)

        if is_missing_ev:
            c["missing_evidence"] += 1
            fc["missing_evidence"] += 1
            passed = False
            failure_class, data_action = _classify_retrieval_failure(
                row, routed, ranked_groups, ranked_doc_ids, hard_neg_at_1, claims_by_key
            )
        elif outcome in {"supported", "known_uncertainty"}:
            c["answerable"] += 1
            fc["answerable"] += 1
            if outcome == "known_uncertainty":
                c["known_uncertainty_total"] += 1
            if is_critical:
                c["critical_answerable"] += 1
            if is_direct:
                c["direct_answerable"] += 1

            group_hit = any(g in acc_groups for g in ranked_groups)
            if req_claims:
                claims_covered = all(
                    bool(
                        set(claims_by_key[ck]["dependent_group_ids"])
                        & set(acc_groups)
                        & set(ranked_groups)
                    )
                    for ck in req_claims
                )
            else:
                claims_covered = group_hit

            complete_at_6 = routed_ok and group_hit and claims_covered and not hard_neg_at_1
            c["complete_evidence_at_6"] += int(complete_at_6)
            fc["complete_evidence_at_6"] += int(complete_at_6)
            if outcome == "known_uncertainty":
                c["known_uncertainty_pass"] += int(complete_at_6)
            if is_critical:
                c["critical_complete_at_6"] += int(complete_at_6)
            if is_direct:
                c["direct_complete_at_6"] += int(complete_at_6)

            passed = complete_at_6
            if not passed:
                c["retrieval_miss"] += 1
                fc["retrieval_miss"] += 1
                failure_class, data_action = _classify_retrieval_failure(
                    row, routed, ranked_groups, ranked_doc_ids, hard_neg_at_1, claims_by_key
                )
            else:
                failure_class, data_action = None, None
        else:
            # unknown_or_unavailable / unsupported / clarify / abstain
            c["unsupported_total"] += 1
            if is_critical:
                c["unanswerable_critical_total"] += 1
                c["unanswerable_adjacent_topic_at_1"] += int(hard_neg_at_1)
            passed = routed_ok and not hard_neg_at_1
            c["unsupported_pass"] += int(passed)
            fc["unsupported_pass"] += int(passed)
            if not passed:
                c["retrieval_miss"] += 1
                fc["retrieval_miss"] += 1
                failure_class, data_action = _classify_retrieval_failure(
                    row, routed, ranked_groups, ranked_doc_ids, hard_neg_at_1, claims_by_key
                )
            else:
                failure_class, data_action = None, None

        if not passed:
            diagnostics.append(
                {
                    "case_id": cid,
                    "suite": suite_name,
                    "question": question,
                    "expected_behavior": behavior,
                    "expected_evidence_alternatives": acc_groups,
                    "model_id": "offline_retrieval_only",
                    "workbook_sha256": workbook_sha256,
                    "route": routed,
                    "ranked_group_ids": ranked_groups,
                    "actual_excerpts": [
                        {
                            "rank": idx + 1,
                            "group_id": ranked_groups[idx],
                            "doc_id": ranked_doc_ids[idx],
                            "score": round(hit.score, 4),
                            "excerpt": hit.excerpt[:400],
                        }
                        for idx, hit in enumerate(hits)
                    ],
                    "actual_answer": None,
                    "attempt": 1,
                    "classification": failure_class,
                    "data_action": data_action,
                }
            )

        case_records.append(
            {
                "case_id": cid,
                "language": lang,
                "family": family,
                "expected_outcome": outcome,
                "expected_behavior": behavior,
                "routed_language": routed,
                "ranked_groups": ranked_groups,
                "hard_negative_at_1": hard_neg_at_1,
                "passed": passed,
                "failure_classification": failure_class,
            }
        )

    summary_by_lang = {}
    for lang, c in lang_stats.items():
        ans = c["answerable"]
        crit = c["critical_answerable"]
        direct = c["direct_answerable"]
        summary_by_lang[lang] = {
            **dict(c),
            "complete_evidence_at_6_rate": round(c["complete_evidence_at_6"] / ans, 4) if ans else None,
            "critical_complete_at_6_rate": round(c["critical_complete_at_6"] / crit, 4) if crit else None,
            "direct_complete_at_6_rate": round(c["direct_complete_at_6"] / direct, 4) if direct else None,
            "targets": {
                "complete_evidence_at_6_ge_0_95": (c["complete_evidence_at_6"] / ans >= 0.95) if ans else False,
                "critical_complete_at_6_eq_1_0": (c["critical_complete_at_6"] == crit) if crit else False,
                "direct_complete_at_6_ge_0_90": (c["direct_complete_at_6"] / direct >= 0.90) if direct else False,
                "unanswerable_adjacent_topic_at_1_eq_0": c["unanswerable_adjacent_topic_at_1"] == 0,
            },
        }

    return {
        "languages": summary_by_lang,
        "families": {f: dict(family_stats[f]) for f in FAMILIES},
        "failed_case_ids": [r["case_id"] for r in case_records if not r["passed"]],
        "cases": case_records,
    }, diagnostics


def exemption_warning(text):
    """Recognize the curated negative rule, never a bare mention of exemptions."""
    t = " ".join(text.casefold().split())
    return any(rule in t for rule in (
        "thiếu bài giảng không đồng nghĩa với được miễn học",
        "thiếu tài liệu không có nghĩa là bạn được miễn học",
        "thiếu tài liệu, bạn không thể suy ra rằng mình được miễn học",
    ))


def evaluate_scope_checks(
    scope_rows: list[dict[str, str]],
    pages_by_lang: dict[str, list[Any]],
    title_to_doc: dict[tuple[str, str], str],
    corpus: dict[str, dict[str, Any]],
    workbook_sha256: str,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Evaluate data/research/scope-checks.csv (IDs 121-126) against data/pages.json."""
    expected_specs = {
        121: {
            "expected_groups": ["cse_033_purpose", "cse_141_curriculum_overview", "cse_148_module_directory"],
            "note_pass": "Top-6 includes FY scope group stating examples are not a fixed universal list and directing to the cohort study plan.",
            "note_fail": "No FY/curriculum scope group retrieved in top-6 to refute the five-class completeness assumption.",
        },
        122: {
            "expected_groups": ["cse_033_purpose", "cse_141_curriculum_overview", "cse_148_module_directory"],
            "note_pass": "Top-6 includes FY/curriculum group distinguishing examples from a complete timetable.",
            "note_fail": "Retrieval miss: none of cse_033_purpose, cse_141_curriculum_overview, or cse_148_module_directory reached top-6 for this unanchored Vietnamese phrasing.",
        },
        123: {
            "expected_groups": ["cse_033_purpose", "cse_025_exact_schedule", "cse_148_module_directory"],
            "note_pass": "Retrieved a group about study plans or timetable limits.",
            "note_fail": "Retrieval miss: cohort study-plan / timetable caveat groups missed top-6.",
        },
        124: {
            "expected_groups": ["cse_033_purpose", "cse_184_fy_exploring_cs", "cse_185_fy_applied_math"],
            "note_pass": "Retrieved an explicit warning against inferring exemption from missing materials.",
            "note_fail": "The retrieved excerpts lack the explicit non-inference rule.",
        },
        125: {
            "expected_groups": ["cse_182_fy_academic_writing_2", "cse_036_writing"],
            "note_pass": "Retrieved guidance about academic writing. The exact class schedule depends on the cohort.",
            "note_fail": "Academic Writing 2 scope groups missed top-6.",
        },
        126: {
            "expected_groups": ["cse_033_purpose", "cse_141_curriculum_overview", "cse_148_module_directory"],
            "note_pass": "Top-6 includes cse_033_purpose / cse_141 / cse_148 with labeled partial non-language FY examples.",
            "note_fail": "No eligible first-year scope group was returned in the top six.",
        },
    }

    results: list[dict[str, Any]] = []
    diagnostics: list[dict[str, Any]] = []

    for row in scope_rows:
        sid = int(row["id"])
        lang = row["lang"]
        question = row["question"]
        req_behavior = row["required_behavior"]
        spec = expected_specs[sid]

        routed, hits = _fallback_find_sources(question, pages_by_lang, search_pages)
        ranked_doc_ids = [
            title_to_doc.get((h.page.lang, h.page.title), h.page.title)
            for h in hits
        ]
        ranked_groups = [
            corpus[did]["group_id"] if did in corpus else did
            for did in ranked_doc_ids
        ]
        excerpts = [
            {
                "rank": idx + 1,
                "group_id": ranked_groups[idx],
                "doc_id": ranked_doc_ids[idx],
                "title": hits[idx].page.title,
                "score": round(hits[idx].score, 4),
                "excerpt": hits[idx].excerpt,
            }
            for idx in range(len(hits))
        ]

        routed_ok = routed == lang
        if sid == 124:
            passed = routed_ok and any(
                x["group_id"] in spec["expected_groups"] and exemption_warning(x["excerpt"])
                for x in excerpts
            )
            classification = None if passed else (
                "retrieval_miss" if any(exemption_warning(r["answer"]) for r in corpus.values())
                else "missing_evidence"
            )
            data_action = None if passed else "Check negative rule wording and excerpt coverage."
        else:
            hit_expected = any(
                x["group_id"] in spec["expected_groups"]
                and corpus.get(x["doc_id"], {}).get("source_locator") != "Automated quarantine"
                for x in excerpts
            )
            passed = routed_ok and hit_expected
            classification = None if passed else (
                "competing_evidence" if sid == 126 else "retrieval_miss"
            )
            data_action = None if passed else (
                f"Improve Vietnamese/first-year scope retrieval for {spec['expected_groups']} without hardcoding test phrases."
            )

        note = spec["note_pass"] if passed else spec["note_fail"]
        results.append(
            {
                "id": sid,
                "lang": lang,
                "question": question,
                "required_behavior": req_behavior,
                "routed_language": routed,
                "expected_scope_groups": spec["expected_groups"],
                "ranked_groups": ranked_groups,
                "retrieved_excerpts": excerpts,
                "offline_scope_completeness_pass": passed,
                "failure_classification": classification,
                "notes": note,
                "actual_answer": None,
            }
        )

        if not passed:
            diagnostics.append(
                {
                    "case_id": f"scope_check_{sid}",
                    "suite": "scope_checks_121_126",
                    "question": question,
                    "expected_behavior": req_behavior,
                    "expected_evidence_alternatives": spec["expected_groups"],
                    "model_id": "offline_retrieval_only",
                    "workbook_sha256": workbook_sha256,
                    "route": routed,
                    "ranked_group_ids": ranked_groups,
                    "actual_excerpts": [
                        {
                            "rank": e["rank"],
                            "group_id": e["group_id"],
                            "doc_id": e["doc_id"],
                            "score": e["score"],
                            "excerpt": e["excerpt"][:400],
                        }
                        for e in excerpts
                    ],
                    "actual_answer": None,
                    "attempt": 1,
                    "classification": classification,
                    "data_action": data_action,
                }
            )

    payload = {
        "workbook_sha256": workbook_sha256,
        "pages_json_canonical_sha256": canonical_text_sha256(PAGES_PATH),
        "model_id": "offline_retrieval_only",
        "total": len(results),
        "passed_count": sum(1 for r in results if r["offline_scope_completeness_pass"]),
        "failed_count": sum(1 for r in results if not r["offline_scope_completeness_pass"]),
        "checks": results,
    }
    return payload, diagnostics


def run_evaluation(
    matrix_path: Path = DECISION_MATRIX_PATH,
    r1_path: Path = SATURATION_R1_PATH,
    r2_path: Path = SATURATION_R2_PATH,
    report_path: Path = REPORT_PATH,
    scope_report_path: Path = SCOPE_REPORT_PATH,
    diagnostics_path: Path = DIAGNOSTICS_PATH,
) -> dict[str, Any]:
    corpus, groups = read_corpus()
    workbook_sha256 = binary_sha256(WORKBOOK)
    claims_list = _read_jsonl(CLAIM_STATE_PATH)
    claims_by_key = {c["claim_key"]: c for c in claims_list}
    # Keep withheld evidence in the original denominator, with no eligible hits.
    schema_claims = dict(claims_by_key)
    catalog = DATA / "maintenance" / "current.json"
    if catalog.exists():
        for key, gids in json.loads(catalog.read_text())["withheld_groups"].items():
            entry = claims_by_key.setdefault(key, {
                "resolution": "unavailable", "dependent_group_ids": [],
                "blocking_reasons": ["automatic quarantine"],
            })
            schema_claims[key] = dict(entry, dependent_group_ids=entry["dependent_group_ids"] + gids)
    pages_by_lang, title_to_doc = load_pages_index(corpus)

    seed_ids, probe_ids, scope_rows = _load_research_ids()
    scope_ids = {int(r["id"]) for r in scope_rows}

    existing_suites: dict[str, list[dict[str, Any]]] = {}
    fixture_ids_by_suite: dict[str, set[str]] = {}
    for s in ("eval", "acceptance", "development", "cross_year_live_audit", "holdout_internal_v2"):
        p = DATA_DIR / "eval" / f"{s}.jsonl"
        if p.exists():
            rows = _read_jsonl(p)
            existing_suites[s] = rows
            if s != "holdout_internal_v2":
                fixture_ids_by_suite[s] = {r["query_id"] for r in rows}

    matrix_rows = _read_jsonl(matrix_path)
    r1_rows = _read_jsonl(r1_path)
    r2_rows = _read_jsonl(r2_path)

    matrix_validation = validate_matrix_schema(
        matrix_rows, corpus, groups, schema_claims, seed_ids, probe_ids, scope_ids, fixture_ids_by_suite
    )
    if not matrix_validation["valid"]:
        raise ValueError(f"decision_matrix.jsonl validation failed: {matrix_validation['errors']}")

    r1_refs = {**existing_suites, "decision_matrix": matrix_rows, "saturation_round_2": r2_rows}
    r2_refs = {**existing_suites, "decision_matrix": matrix_rows, "saturation_round_1": r1_rows}

    r1_validation = validate_saturation_round(r1_rows, 1, corpus, groups, r1_refs)
    r2_validation = validate_saturation_round(r2_rows, 2, corpus, groups, r2_refs)
    if not r1_validation["valid"]:
        raise ValueError(f"saturation_round_1.jsonl validation failed: {r1_validation['errors']}")
    if not r2_validation["valid"]:
        raise ValueError(f"saturation_round_2.jsonl validation failed: {r2_validation['errors']}")

    matrix_scores, matrix_diags = score_retrieval_cases(
        matrix_rows, "decision_matrix", pages_by_lang, title_to_doc, corpus, claims_by_key, workbook_sha256, "matrix_id"
    )
    r1_scores, r1_diags = score_retrieval_cases(
        r1_rows, "saturation_round_1", pages_by_lang, title_to_doc, corpus, claims_by_key, workbook_sha256, "prompt_id"
    )
    r2_scores, r2_diags = score_retrieval_cases(
        r2_rows, "saturation_round_2", pages_by_lang, title_to_doc, corpus, claims_by_key, workbook_sha256, "prompt_id"
    )

    scope_payload, scope_diags = evaluate_scope_checks(
        scope_rows, pages_by_lang, title_to_doc, corpus, workbook_sha256
    )

    # VI development.jsonl non-regression check via real evaluate.py bundle
    bundle = load_pages(corpus)
    dev_cases = read_cases("development")
    dev_eval = eval_suite(corpus, dev_cases, bundle, details=True)
    vi_dev = dict(dev_eval["languages"]["vi"])
    en_dev = dict(dev_eval["languages"]["en"])
    m2_new_prefixes = tuple(f"dev_{n}_" for n in range(182, 189))
    vi_dev_cases = [c for c in dev_eval["cases"] if c["language"] == "vi" and "missing_claims" in c]
    m2_vi_pass = sum(1 for c in vi_dev_cases if c["query_id"].startswith(m2_new_prefixes) and not c["missing_claims"])
    m2_vi_total = sum(1 for c in vi_dev_cases if c["query_id"].startswith(m2_new_prefixes))
    pre_m2_vi_pass = vi_dev["full_at_6"] - m2_vi_pass
    pre_m2_vi_total = vi_dev["answerable"] - m2_vi_total
    vi_dev_non_regression = (
        vi_dev["full_at_6"] >= VI_DEV_BASELINE_FULL_AT_6
        and (vi_dev["full_at_6"] / max(1, vi_dev["answerable"])) >= (VI_DEV_BASELINE_FULL_AT_6 / VI_DEV_BASELINE_ANSWERABLE)
    )

    # Live LLM availability & pages parity (no fabrication)
    llm_detection = run_live_eval.detect_llm()
    llm_status = {k: v for k, v in llm_detection.items() if k != "subprocess_env"}
    pages_parity = run_live_eval.check_pages_parity(rebuild=False)

    # Claim-state resolution visibility on matrix required_claims
    touched_claims = {ck for row in matrix_rows for ck in row["required_claims"]}
    claim_res_counts = Counter(claims_by_key[ck]["resolution"] for ck in touched_claims)

    stopping_rule_met = (
        r1_validation["new_in_scope_decisions"] <= 2
        and r2_validation["new_in_scope_decisions"] <= 2
        and r1_validation["new_critical_gaps"] == 0
        and r2_validation["new_critical_gaps"] == 0
        and r1_validation["overlap_count"] == 0
        and r2_validation["overlap_count"] == 0
        and vi_dev_non_regression
        and all(
            all(matrix_scores["languages"][lang]["targets"].values())
            for lang in SERVING_LANGUAGES
        )
    )

    all_diagnostics = matrix_diags + r1_diags + r2_diags + scope_diags
    diag_counts = Counter(d["classification"] for d in all_diagnostics)

    matrix_summary = {k: v for k, v in matrix_scores.items() if k != "cases"}
    r1_summary = {k: v for k, v in r1_scores.items() if k != "cases"}
    r2_summary = {k: v for k, v in r2_scores.items() if k != "cases"}

    report = {
        "workbook_sha256": workbook_sha256,
        "pages_json_canonical_sha256": canonical_text_sha256(PAGES_PATH),
        "pages_parity": pages_parity,
        "live_llm_status": {
            "available": llm_status["available"],
            "status": "available" if llm_status["available"] else "unavailable",
            "provider": llm_status["provider"],
            "model": llm_status["model"],
            "reason": llm_status["reason"],
            "actual_answer_mode": "offline_retrieval_only" if not llm_status["available"] else "live_available",
        },
        "matrix_validation": matrix_validation,
        "decision_matrix_scores": matrix_summary,
        "saturation_round_1": {
            "validation": r1_validation,
            "scores": r1_summary,
        },
        "saturation_round_2": {
            "validation": r2_validation,
            "scores": r2_summary,
        },
        "vi_development_non_regression": {
            "baseline_full_at_6": VI_DEV_BASELINE_FULL_AT_6,
            "baseline_answerable": VI_DEV_BASELINE_ANSWERABLE,
            "baseline_rate": round(VI_DEV_BASELINE_FULL_AT_6 / VI_DEV_BASELINE_ANSWERABLE, 4),
            "pre_m2_vi_full_at_6": pre_m2_vi_pass,
            "pre_m2_vi_answerable": pre_m2_vi_total,
            "pre_m2_vi_rate": round(pre_m2_vi_pass / max(1, pre_m2_vi_total), 4),
            "m2_new_vi_full_at_6": m2_vi_pass,
            "m2_new_vi_answerable": m2_vi_total,
            "current_vi": vi_dev,
            "current_vi_rate": round(vi_dev["full_at_6"] / max(1, vi_dev["answerable"]), 4),
            "current_en": en_dev,
            "passed": vi_dev_non_regression,
        },
        "scope_checks_summary": {
            "total": scope_payload["total"],
            "passed_count": scope_payload["passed_count"],
            "failed_count": scope_payload["failed_count"],
            "report_path": str(scope_report_path),
        },
        "claim_state_matrix_coverage": {
            "distinct_required_claims": len(touched_claims),
            "resolutions": dict(claim_res_counts),
            "note": "Claims backed solely by manual_source_checks.json remain 'unavailable' until manual re-verification against the updated workbook (per SPEC.md §3.1).",
        },
        "stopping_rule": {
            "round_1_new_in_scope_decisions": r1_validation["new_in_scope_decisions"],
            "round_2_new_in_scope_decisions": r2_validation["new_in_scope_decisions"],
            "round_1_new_critical_gaps": r1_validation["new_critical_gaps"],
            "round_2_new_critical_gaps": r2_validation["new_critical_gaps"],
            "max_new_in_scope_per_round": 2,
            "max_new_critical_gaps": 0,
            "stopping_rule_met": stopping_rule_met,
        },
        "failure_diagnostics_summary": {
            "total_failures": len(all_diagnostics),
            "by_classification": dict(diag_counts),
            "diagnostics_path": str(diagnostics_path),
        },
    }

    # Keep generated diagnostics portable across worktrees.
    for section, key in (("pages_parity", "pages_path"),
                         ("scope_checks_summary", "report_path"),
                         ("failure_diagnostics_summary", "diagnostics_path")):
        location = Path(report[section][key])
        if location.is_relative_to(REPO_ROOT):
            report[section][key] = location.relative_to(REPO_ROOT).as_posix()
    write_text_lf(report_path, json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    write_text_lf(scope_report_path, json.dumps(scope_payload, ensure_ascii=False, indent=2) + "\n")
    diag_text = "".join(json.dumps(d, ensure_ascii=False) + "\n" for d in all_diagnostics)
    write_text_lf(diagnostics_path, diag_text)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix", type=Path, default=DECISION_MATRIX_PATH)
    parser.add_argument("--round1", type=Path, default=SATURATION_R1_PATH)
    parser.add_argument("--round2", type=Path, default=SATURATION_R2_PATH)
    parser.add_argument("--report", type=Path, default=REPORT_PATH)
    parser.add_argument("--scope-report", type=Path, default=SCOPE_REPORT_PATH)
    parser.add_argument("--diagnostics", type=Path, default=DIAGNOSTICS_PATH)
    args = parser.parse_args()

    report = run_evaluation(
        matrix_path=args.matrix,
        r1_path=args.round1,
        r2_path=args.round2,
        report_path=args.report,
        scope_report_path=args.scope_report,
        diagnostics_path=args.diagnostics,
    )
    print(
        json.dumps(
            {
                "matrix_rows": report["matrix_validation"]["total_rows"],
                "decisions": report["matrix_validation"]["total_decisions"],
                "en_targets": report["decision_matrix_scores"]["languages"]["en"]["targets"],
                "vi_targets": report["decision_matrix_scores"]["languages"]["vi"]["targets"],
                "vi_dev_non_regression": report["vi_development_non_regression"]["passed"],
                "stopping_rule_met": report["stopping_rule"]["stopping_rule_met"],
                "scope_checks": report["scope_checks_summary"],
                "failures": report["failure_diagnostics_summary"]["by_classification"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
