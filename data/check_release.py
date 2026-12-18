"""Run data release gates and produce a machine-readable scorecard."""
import argparse
from collections import Counter, defaultdict
from datetime import date, timedelta
from hashlib import sha256
import json
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path
import re

from evaluate import evaluate, load_pages
from validate import (
    DATA, SUITES, WORKBOOK, binary_sha256, canonical_text_sha256, normalized,
    read_cases, read_corpus, strict_issues, validate_evaluation, write_text_lf,
)

BAD_SOURCE_STATES = {"missing", "unavailable", "unexpected_destination", "redirect_limit", "locator_unmatched"}
_SENTENCE_ABBR_RE = re.compile(
    r"\b(?:B\.Sc|M\.Sc|Arts?|e\.g|i\.e|etc|No|Dr|Prof|bzw|z\.B|u\.a|d\.h|ca|Abs|Nr|TP\.HCM)\.",
    re.I,
)
_URL_OR_DOMAIN_RE = re.compile(
    r'https?://[^\s<>"]+|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:edu\.vn|vn|de|com|org|net)\b',
    re.I,
)


def meets(n, numerator, denominator, target):
    return n[denominator] > 0 and n[numerator]/n[denominator] >= target


def retrieval_gate(report, language):
    n = report["languages"][language]
    serving = language != "de"
    crit_neg_at_1 = n.get("answerable_critical_negative_at_1", n["critical_negative_at_1"])
    return all((
        meets(n, "full_at_6", "answerable", .95 if serving else .90),
        meets(n, "any_at_6", "answerable", .99 if serving else .95),
        meets(n, "critical_full_at_6", "critical_answerable", 1 if serving else .95),
        meets(n, "single_fact_at_1", "single_fact", .90 if serving else .85),
        not serving or (n["cases"] - n["language_mismatches"])/max(1, n["cases"]) >= .99,
        crit_neg_at_1 == 0,
    ))


def split_sentences(text):
    """Split answer text into sentences while ignoring URLs, decimals, and common abbreviations."""
    s = _URL_OR_DOMAIN_RE.sub("URL", text or "")
    s = _SENTENCE_ABBR_RE.sub(lambda m: m.group(0).replace(".", "<DOT>"), s)
    s = re.sub(r"(?<=\d)\.(?=\d)", "<DOT>", s)
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", s) if part.strip()]


def scoring_integrity_fraction(benchmark, corpus):
    """Fraction of answerable cases with structured claims and narrower spans on multi-sentence answers."""
    answerable = [case for case in benchmark if case.get("answerability") == "answerable"]
    if not answerable:
        return 0.0
    valid = 0
    for case in answerable:
        if "claims" not in case or not case["claims"]:
            continue
        spans = [
            (alt["doc_id"], span["text"])
            for claim in case["claims"]
            for alt in claim.get("alternatives", [])
            for span in alt.get("spans", [])
        ]
        if not spans:
            spans = [
                (item["doc_id"], span["text"])
                for item in case.get("gold", [])
                for span in item.get("spans", [])
            ]
        multi_docs = {
            doc_id for doc_id, _ in spans
            if doc_id in corpus and len(split_sentences(corpus[doc_id]["answer"])) > 1
        }
        if not multi_docs or any(
            doc_id in multi_docs and len(span_text.strip()) < len(corpus[doc_id]["answer"].strip())
            for doc_id, span_text in spans
        ):
            valid += 1
    return valid / len(answerable)


def answer_gate(capture_path, grades_path, workbook_hash, holdout_hash):
    if capture_path is None or grades_path is None:
        return {"status": "unmeasured"}
    from evaluate_answers import summarize
    capture = json.loads(capture_path.read_text())
    grades = json.loads(grades_path.read_text())
    if (capture.get("corpus_sha256") != workbook_hash
            or capture.get("fixture_sha256") != holdout_hash
            or capture.get("suite") != "holdout" or not capture.get("model")):
        raise ValueError("Answer evidence must identify the exact model and current holdout and workbook")
    metrics = {}
    for lang in ("en", "vi"):
        subset = [record for record in capture["records"] if record["language"] == lang]
        keys = {(record["case_id"], record["attempt"]) for record in subset}
        counts = summarize({"records": subset}, [grade for grade in grades
                           if (grade["case_id"], grade["attempt"]) in keys])
        passed = (counts["ungraded"] == counts["request_errors"] == 0
                  and counts["critical_fabrication"] == counts["critical_wrong_behavior"] == 0
                  and meets(counts, "correct", "answerable", .98)
                  and meets(counts, "complete", "answerable", .95)
                  and meets(counts, "critical_correct", "critical_answerable", 1)
                  and meets(counts, "citations_supported", "citations_total", .98)
                  and meets(counts, "correct_behavior", "nonanswerable", .98)
                  and len(keys) == len(subset))
        metrics[lang] = {"passed": passed, "counts": counts}
    expected = {(case["query_id"], attempt) for case in read_cases("holdout")
                if case["language"] in {"en", "vi"}
                for attempt in range(1, 4 if case.get("critical") else 2)}
    actual = {(record["case_id"], record["attempt"]) for record in capture["records"]}
    passed = expected == actual and all(item["passed"] for item in metrics.values())
    return {"status": "passed" if passed else "blocked", "languages": metrics}


def benchmark_overlaps(cases, corpus):
    """Flag close cross-suite and benchmark-to-serving question pairs."""
    def tokens(value):
        from unicodedata import normalize, combining
        folded = "".join(ch for ch in normalize("NFKD", value.casefold().replace("đ", "d"))
                         if not combining(ch))
        return normalized(folded)
    prompts = [(suite, case["language"], case["query_id"], tokens(case["question"]))
               for suite, entries in cases.items() for case in entries]
    prompts.extend(("serving", row["language"], rid, tokens(row["question"]))
                   for rid, row in corpus.items())
    alerts = []
    for (a, la, ida, qa), (b, lb, idb, qb) in combinations(prompts, 2):
        if a == b or la != lb:
            continue
        if qa != qb:
            left, right = set(qa.split()), set(qb.split())
            if len(left & right)/max(1, len(left | right)) < .75:
                continue
            if SequenceMatcher(None, qa, qb, autojunk=False).ratio() < .86:
                continue
        alerts.append({"suites": [a,b], "ids": [ida,idb]})
    return alerts


def applicability_fraction(issues, total):
    rejected = set().union(*(issues.get(k, []) for k in
                             ("temporal_scope", "scope_not_in_answer", "misleading_multi_year")))
    return 1 - min(total, len(rejected))/total


def source_review_coverage(ledger, groups, workbook_hash):
    reviewed = ledger.get("groups", [])
    by_group = {entry["group_id"]: entry for entry in reviewed}
    ledger_matches = (
        ledger.get("workbook_sha256") == workbook_hash
        and len(by_group) == len(reviewed)
        and by_group.keys() == groups.keys()
    )
    if not ledger_matches:
        return {"ledger_matches_workbook": False, "reviewed_groups": 0,
                "structured_groups": 0, "inconsistent_groups": sorted(groups)}

    inconsistent = []
    structured = 0
    for gid, rows in groups.items():
        entry = by_group[gid]
        confirmed = set(entry.get("confirmed_claim_ids", []))
        complete = True
        for row in rows:
            try:
                claims = json.loads(row.get("claim_evidence") or "[]")
            except (ValueError, TypeError):
                claims = []
            if not isinstance(claims, list):
                claims = []
            ids = {claim["claim_id"] for claim in claims
                   if isinstance(claim, dict) and isinstance(claim.get("claim_id"), str)
                   and claim["claim_id"]}
            if (ids != confirmed or row.get("source_checked_at") != entry.get("source_checked_at")
                    or row.get("source") not in entry.get("source_urls", [])):
                inconsistent.append(gid)
                break
            complete &= bool(ids) and len(ids) == len(claims)
        else:
            structured += int(complete)
    return {"ledger_matches_workbook": True, "reviewed_groups": len(groups) - len(inconsistent),
            "structured_groups": structured, "inconsistent_groups": inconsistent}


def current_source_report(report, workbook_hash, anchors_hash, today=None):
    today = today or date.today()
    if (report.get("workbook_sha256") != workbook_hash
            or report.get("source_anchors_sha256") != anchors_hash):
        return False
    try:
        inspected_on = date.fromisoformat(report["checked_at"])
    except (KeyError, TypeError, ValueError):
        return False
    return inspected_on <= today <= inspected_on + timedelta(days=7)


def accepted_manual_sources(entries, workbook_hash, expected_groups, source_rows, today=None):
    """Use bounded, workbook-specific manual review when extraction is unavailable."""
    today = today or date.today()
    if entries.get("workbook_sha256") != workbook_hash:
        return set()
    accepted = set()
    for record in entries.get("reviews", []):
        url = record.get("url")
        source = source_rows.get(url, {})
        if url not in expected_groups or source.get("state") not in {"manual_pdf", "manual_render"}:
            continue
        if (source.get("http_status") != 200 or source.get("changed") or not source.get("sha256")
                or record.get("audit_sha256") != source.get("sha256")
                or not record.get("reviewer") or not record.get("review_method")):
            continue
        try:
            checked = date.fromisoformat(record["verified_on"])
            expires = date.fromisoformat(record["expires_on"])
            checks = record["checks"]
            covered = {check["group_id"] for check in checks
                       if check["locator"] and check["finding"]}
        except (KeyError, TypeError, ValueError):
            continue
        if checked <= today <= expires <= checked + timedelta(days=30) and expected_groups[url] <= covered:
            accepted.add(url)
    return accepted


def expiring_manual_checks(entries, today=None, within_days=7):
    """Return manual reviews expiring within [0, within_days] days."""
    today = today or date.today()
    warnings = []
    for record in entries.get("reviews", []):
        url = record.get("url")
        if not url:
            continue
        try:
            expires = date.fromisoformat(record["expires_on"])
        except (KeyError, TypeError, ValueError):
            continue
        days_remaining = (expires - today).days
        if 0 <= days_remaining <= within_days:
            warnings.append({
                "url": url,
                "expires_on": expires.isoformat(),
                "days_remaining": days_remaining,
            })
    warnings.sort(key=lambda item: (item["days_remaining"], item["url"]))
    return warnings


def source_monitoring_status(source_report, all_urls, critical_urls, manual_accepted, source_current):
    """Assess all monitored URLs in source_audit.json and compute Gate C & rubric score."""
    source_rows = {
        row["url"]: row for row in source_report.get("sources", [])
        if isinstance(row, dict) and row.get("url")
    }
    monitored = set(source_rows) | set(all_urls)
    failed_urls = sorted(
        url for url in monitored
        if url not in source_rows
        or source_rows[url].get("http_status") != 200
        or source_rows[url].get("state") in BAD_SOURCE_STATES
        or bool(source_rows[url].get("changed"))
    )
    unanchored_accessible = sorted(
        url for url, row in source_rows.items()
        if row.get("state") == "accessible" and not row.get("checked_anchors")
    )
    anchored_accessible = {
        url for url, row in source_rows.items()
        if row.get("state") == "accessible"
        and row.get("http_status") == 200
        and not row.get("changed")
        and row.get("checked_anchors")
    }
    unresolved_critical = sorted(set(critical_urls) - set(manual_accepted) - anchored_accessible)
    unresolved_monitored = set(unresolved_critical) | set(unanchored_accessible) | set(failed_urls)
    sources_ok = bool(source_current) and not unresolved_critical and not failed_urls
    score = 5 * (1 - len(unresolved_monitored) / max(1, len(monitored))) if source_current else 0
    return {
        "sources_ok": sources_ok,
        "score": score,
        "monitored_count": len(monitored),
        "failed_source_urls": failed_urls,
        "unanchored_accessible_urls": unanchored_accessible,
        "anchored_accessible_urls": anchored_accessible,
        "unresolved_critical_urls": unresolved_critical,
    }


def compact_report(report):
    """Return a compact release scorecard omitting verbose per-case listings."""
    compacted = dict(report)
    compacted["suites"] = {
        suite: {
            "languages": suite_report["languages"],
            "full_at_6_wilson_95": suite_report["full_at_6_wilson_95"],
            "failed_case_ids": sorted(
                c["query_id"]
                for c in suite_report.get("cases", [])
                if c.get("missing_claims") or c.get("hard_negative_at_1")
            ),
        }
        for suite, suite_report in report.get("suites", {}).items()
    }
    return compacted


def build_coverage_report(report, cases, groups, serving_languages):
    """Build coverage.json matching workbook and benchmark SHA-256 hashes."""
    existing_path = DATA / "eval" / "reports" / "coverage.json"
    outstanding = [
        "Transcript requests and academic leave",
        "Current cohort graduation checklist",
        "Dormitory deposits and contracts",
        "Student IDs and insurance",
        "Exchange applications and funding",
    ]
    if existing_path.exists():
        try:
            existing = json.loads(existing_path.read_text(encoding="utf-8"))
            if isinstance(existing.get("outstanding_workflows"), list):
                outstanding = existing["outstanding_workflows"]
        except (OSError, json.JSONDecodeError):
            pass

    eval_groups = {
        gid for suite_cases in cases.values()
        for case in suite_cases for gid in case.get("acceptable_groups", [])
    }
    dev_cases = cases.get("development", [])
    dedicated_dev_groups = {
        case.get("target_group")
        for case in dev_cases
        if case.get("answerability") == "answerable"
        and case.get("target_group") in case.get("acceptable_groups", [])
    }
    holdout_cases = cases.get("holdout", [])
    holdout_hash = report.get("hashes", {}).get("holdout")
    if holdout_cases and holdout_hash:
        holdout_paired = len({c.get("scenario_id") for c in holdout_cases if c.get("scenario_id")})
        holdout_by_lang = {
            lang: {
                "answerable": sum(c["language"] == lang and c["answerability"] == "answerable" for c in holdout_cases),
                "unsupported_or_clarify": sum(c["language"] == lang and c["answerability"] == "unanswerable" for c in holdout_cases),
                "critical_answerable": sum(c["language"] == lang and c["answerability"] == "answerable" and bool(c.get("critical")) for c in holdout_cases),
                "critical_unsupported_or_clarify": sum(c["language"] == lang and c["answerability"] == "unanswerable" and bool(c.get("critical")) for c in holdout_cases),
            }
            for lang in sorted({c["language"] for c in holdout_cases})
        }
    else:
        holdout_paired = 0
        holdout_hash = None
        holdout_by_lang = {}

    critical_count = sum(1 for rows in groups.values() if rows[0].get("risk_level") == "critical")
    dev_comp = report.get("development_composition", {})
    return {
        "groups": len(groups),
        "evaluation_groups": len(eval_groups),
        "dedicated_development_groups": len(dedicated_dev_groups),
        "missing_evaluation_groups": sorted(set(groups) - eval_groups),
        "outstanding_workflows": outstanding,
        "assessment": {
            "workbook_sha256": report["workbook_sha256"],
            "development_sha256": report.get("hashes", {}).get("development"),
            "groups_at_dedicated_minimum": report["development_groups_at_required_minimum"],
            "critical_groups": critical_count,
            "development_composition": {
                lang: dev_comp[lang] for lang in sorted(serving_languages) if lang in dev_comp
            },
            "development_cases": len(dev_cases),
            "unresolved_critical_source_urls": report["unresolved_critical_source_urls"],
            "holdout_cases": len(holdout_cases),
            "holdout_paired_scenarios": holdout_paired,
            "holdout_sha256": holdout_hash,
            "holdout_independently_reviewed": bool(report["independent_holdout"]),
            "holdout_by_language": holdout_by_lang,
        },
    }


def release(capture_path=None, grades_path=None, today=None):
    corpus, groups = read_corpus()
    validate_evaluation(corpus, groups)
    bundle = load_pages(corpus)
    if today is None:
        issues = strict_issues(corpus, groups)
    else:
        from quality import quality_issues, validate_claim_state
        issues = quality_issues(corpus, groups, today=today)
        claim_state_path = DATA / "eval" / "claim_state.jsonl"
        if claim_state_path.exists():
            for kind, entries in validate_claim_state(corpus, claim_state_path).items():
                issues.setdefault(kind, []).extend(entries)
    fixtures = {suite: DATA/"eval"/f"{suite}.jsonl" for suite in SUITES}
    cases = {k: read_cases(k) if p.exists() else [] for k, p in fixtures.items()}
    measured = {suite: evaluate(corpus, rows, bundle) for suite, rows in cases.items() if rows}
    benchmark = [case for suite in cases.values() for case in suite]
    order = evaluate(corpus, benchmark, bundle)
    native_pass_critical = {
        r["query_id"] for r in order["cases"]
        if r.get("critical") and r.get("missing_claims") == []
    }
    native_fail_critical = {
        r["query_id"] for r in order["cases"]
        if r.get("critical") and bool(r.get("missing_claims"))
    }
    spread = {l: 0.0 for l in order["languages"]}
    pass_to_fail = set()
    fail_to_pass = set()
    for seed in range(20):
        report = evaluate(corpus, benchmark, bundle, seed)
        for lang, n in report["languages"].items():
            drift = abs(n["full_at_6"] - order["languages"][lang]["full_at_6"])/max(1,n["answerable"])
            spread[lang] = max(spread[lang], drift)
        pass_to_fail.update(
            r["query_id"] for r in report["cases"]
            if r["query_id"] in native_pass_critical and bool(r.get("missing_claims"))
        )
        fail_to_pass.update(
            r["query_id"] for r in report["cases"]
            if r["query_id"] in native_fail_critical and r.get("missing_claims") == []
        )
    critical_order_sensitive = pass_to_fail | fail_to_pass
    dev = cases["development"]
    coverage = Counter((c["target_group"], c["language"]) for c in dev
                       if c["answerability"] == "answerable" and c.get("target_group") in c["acceptable_groups"])
    critical_groups = {gid for gid, rows in groups.items() if rows[0].get("risk_level") == "critical"}
    boundaries = Counter((case.get("target_group"), case["language"]) for case in dev
                         if case.get("query_type") == "boundary")
    counts = {lang: {
        "cross_hop": sum(c["language"] == lang and c["query_type"] == "cross_chunk" for c in dev),
        "unsupported": sum(c["language"] == lang and c["answerability"] == "unanswerable" for c in dev),
        "critical_groups_with_three_boundary_cases": sum(boundaries[g, lang] >= 3 for g in critical_groups),
    } for lang in bundle[2]}
    holdout = cases["holdout"]
    holdout_population = bool(holdout) and all(
        sum(c["language"] == lang and c["answerability"] == "answerable" for c in holdout) >= 150
        and sum(c["language"] == lang and c["answerability"] == "unanswerable" for c in holdout) >= 50
        and sum(c["language"] == lang and c["answerability"] == "answerable" and c.get("critical") for c in holdout) >= 60
        and sum(c["language"] == lang and c["answerability"] == "unanswerable" and c.get("critical") for c in holdout) >= 25
        for lang in bundle[2])
    holdout_attestation = DATA/"eval/holdout-review.json"
    fixture_digest = lambda p: binary_sha256(p)
    workbook_hash = fixture_digest(WORKBOOK)
    holdout_hash = fixture_digest(fixtures["holdout"]) if fixtures["holdout"].exists() else None
    attestation = json.loads(holdout_attestation.read_text()) if holdout_attestation.exists() else {}
    independent = (holdout_population and bool(attestation.get("reviewer"))
                   and attestation.get("workbook_sha256") == workbook_hash
                   and attestation.get("fixture_sha256") == holdout_hash)
    metrics = {lang: retrieval_gate(measured.get("holdout", measured["acceptance"])
                                    if lang != "de" else measured["acceptance"], lang)
               for lang in order["languages"]}
    structural_keys = {"metadata_schema", "metadata_values", "duplicate_answer", "duplicate_intent",
                       "malformed_text", "related_groups", "metadata_json"}
    freshness_keys = {"overdue", "review_schedule", "temporal_scope", "misleading_multi_year",
                      "scope_not_in_answer", "date_order", "invalid_date",
                      "expired_active_intake", "missing_intake_bounds"}
    structure = not structural_keys.intersection(issues)
    ledger_path = DATA/"eval/reports/source_review.json"
    ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else {}
    provenance = source_review_coverage(ledger, groups, workbook_hash)
    review = (not (set(issues) - structural_keys - freshness_keys)
              and provenance["structured_groups"] == len(groups)
              and provenance["reviewed_groups"] == len(groups))
    freshness = not freshness_keys.intersection(issues)
    sources_path = DATA/"eval/reports/source_audit.json"
    source_report = json.loads(sources_path.read_text()) if sources_path.exists() else {}
    anchors_path = DATA / "eval" / "source_anchors.json"
    source_current = current_source_report(
        source_report, workbook_hash, fixture_digest(anchors_path) if anchors_path.exists() else None, today=today)
    critical_by_url = defaultdict(set)
    urls_by_group = defaultdict(set)
    all_corpus_urls = set()
    for row in corpus.values():
        gid = row["group_id"]
        urls = [row[field] for field in ("source", "secondary_source") if row.get(field)]
        urls.extend(claim["url"] for claim in json.loads(row.get("claim_evidence") or "[]") if claim.get("url"))
        urls_by_group[gid].update(urls)
        all_corpus_urls.update(urls)
        if gid in critical_groups:
            for url in urls:
                critical_by_url[url].add(gid)
    source_rows = {row["url"]: row for row in source_report.get("sources", [])}
    manual_path = DATA / "eval/reports/manual_source_checks.json"
    manual_records = json.loads(manual_path.read_text()) if manual_path.exists() else {}
    manual = accepted_manual_sources(manual_records, workbook_hash, critical_by_url, source_rows, today=today)
    expiring_warnings = expiring_manual_checks(manual_records, today=today)
    monitoring = source_monitoring_status(
        source_report, all_corpus_urls, critical_by_url.keys(), manual, source_current
    )
    unresolved_critical_urls = monitoring["unresolved_critical_urls"]
    sources_ok = monitoring["sources_ok"]
    verified_critical_urls = (manual | monitoring["anchored_accessible_urls"]) if source_current else set()
    inconsistent_groups = set(provenance["inconsistent_groups"])
    reviewed_critical_count = 0
    for gid in critical_groups:
        structured_ok = (
            provenance["ledger_matches_workbook"]
            and gid not in inconsistent_groups
            and all(
                (lambda cs: isinstance(cs, list) and bool(cs) and all(
                    isinstance(c, dict) and isinstance(c.get("claim_id"), str) and bool(c["claim_id"])
                    for c in cs
                ))(json.loads(r.get("claim_evidence") or "[]"))
                for r in groups[gid]
            )
        )
        if structured_ok and urls_by_group[gid] <= verified_critical_urls:
            reviewed_critical_count += 1
    overlap = benchmark_overlaps(cases, corpus)
    multi_document = {}
    for suite, entries in cases.items():
        qids = {case["query_id"] for case in entries if case["query_type"] == "cross_chunk"}
        result = measured.get(suite, {}).get("cases", [])
        multi_document[suite] = {
            lang: {"complete": sum(not row.get("missing_claims") for row in result
                                   if row["query_id"] in qids and row["language"] == lang),
                   "total": sum(row["query_id"] in qids and row["language"] == lang for row in result)}
            for lang in order["languages"]
        }
    coverage_ok = all(coverage[g,l] >= (1 if l == "de" else 2)
                      for g in groups for l in order["languages"])
    composition = all(n["cross_hop"] >= 50 and n["unsupported"] >= 75
                      and n["critical_groups_with_three_boundary_cases"] == len(critical_groups)
                      for n in counts.values())
    frontend_ids = {"workflow_166_vi", "workflow_145_vi", "workflow_161_vi", "workflow_147_vi"}
    frontend_passes = frontend_ids & {row["query_id"] for row in order["cases"]
                                     if row.get("missing_claims") == []}
    stable = max(spread.values()) <= .02 and not critical_order_sensitive
    answers = answer_gate(capture_path, grades_path, workbook_hash, holdout_hash)
    translations = attestation.get("critical_translation_groups") or []
    independent_assurance = independent and critical_groups <= set(translations)
    holdout_multi_doc_ok = (
        holdout_population
        and "holdout" in multi_document
        and all(meets(multi_document["holdout"][lang], "complete", "total", .90) for lang in bundle[2])
    )
    gates = {"A_structure": structure, "B_factual_integrity": review,
             "C_freshness": freshness and sources_ok,
             "D_coverage": coverage_ok and composition and frontend_ids == frontend_passes and not overlap,
             "E_retrieval": all(metrics.values()) and stable and holdout_population and holdout_multi_doc_ok,
             "F_generated_answers": answers["status"] == "passed",
             "G_independent_assurance": independent_assurance}
    data_gates = tuple(gates)[:5]
    score_components = {
        "structure": 15 * structure,
        "claims": 10 * provenance["structured_groups"]/len(groups)
                  * (1 - len(issues.get("claim_provenance", []))/len(corpus)),
        "reviewed_critical": 8 * reviewed_critical_count / max(1, len(critical_groups)),
        "translation_assurance": 7 * len(critical_groups & set(translations))/max(1,len(critical_groups))
                                 if independent else 0,
        "scheduling": 5 * (1 - len(issues.get("review_schedule", []))/len(corpus)),
        "applicability": 5 * applicability_fraction(issues, len(corpus)),
        "source_monitoring": monitoring["score"],
        "student_workflows": 7 * sum(coverage[g,l] >= (1 if l=="de" else 2) for g in groups
                                     for l in order["languages"])/(3*len(groups)),
        "critical_boundaries": 5 * sum(n["critical_groups_with_three_boundary_cases"] for n in counts.values())
                                  / max(1,2*len(critical_groups)),
        "frontend": 3 * len(frontend_passes)/len(frontend_ids),
        "benchmark": 6 * sum(min(1,n["cross_hop"]/50) + min(1,n["unsupported"]/75)
                             for n in counts.values())/4,
        "scoring_integrity": 4 * scoring_integrity_fraction(benchmark, corpus),
        "independence": 5 * independent,
        "retrieval": 7 * sum(metrics.values())/len(metrics) if holdout_population else 0,
        "stability": 3 * stable,
        "generated_answer_evidence": 5 * gates["F_generated_answers"],
    }
    return {"workbook_sha256": workbook_hash,
            "hashes": {k: fixture_digest(p) for k,p in fixtures.items() if p.exists()},
            "canonical_hashes": {k: canonical_text_sha256(p) for k,p in fixtures.items() if p.exists()},
            "source_anchors_sha256": fixture_digest(anchors_path) if anchors_path.exists() else None,
            "canonical_source_anchors_sha256": canonical_text_sha256(anchors_path) if anchors_path.exists() else None,
            "rows": len(corpus), "groups": len(groups), "reviewed_rows": sum(bool(r["review_evidence"]) for r in corpus.values()),
            "status": "passed" if all(gates.values()) else "blocked", "gates": gates,
            "end_to_end": answers, "independent_holdout": independent,
            "data_readiness": all(gates[k] for k in data_gates),
            "source_audit_matches_workbook": source_current,
            "source_review_coverage": provenance,
            "rubric_version": 2,
            "manual_source_checks_accepted": sorted(manual),
            "expiring_manual_checks_within_7d": expiring_warnings,
            "monitored_source_urls_count": monitoring["monitored_count"],
            "failed_source_urls": monitoring["failed_source_urls"],
            "unanchored_accessible_urls": monitoring["unanchored_accessible_urls"],
            "unresolved_critical_source_urls": unresolved_critical_urls,
            "development_composition": counts, "frontend_passes": sorted(frontend_passes),
            "benchmark_overlaps": overlap, "multi_document": multi_document,
            "rubric_components": {k: round(v,3) for k,v in score_components.items()},
            "rubric_evidence_score": round(sum(score_components.values()),2),
            "certified_score": None, "quality_issues": issues,
            "development_groups_by_language": {l: sum(coverage[g,l] > 0 for g in groups) for l in order["languages"]},
            "development_groups_at_required_minimum": {l: sum(coverage[g,l] >= (1 if l == "de" else 2)
                                                               for g in groups) for l in order["languages"]},
            "retrieval_targets_met": metrics, "permutation_max_full_rate_drift": spread,
            "critical_order_sensitive_cases": sorted(critical_order_sensitive),
            "critical_order_sensitive_breakdown": {
                "native_pass_to_shuffled_fail": sorted(pass_to_fail),
                "native_fail_to_shuffled_pass": sorted(fail_to_pass),
            },
            "suites": measured}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--grades", type=Path)
    parser.add_argument("--no-coverage", action="store_true")
    args = parser.parse_args()
    if bool(args.capture) != bool(args.grades):
        parser.error("--capture and --grades must be used together")
    report = release(args.capture, args.grades)
    compact = compact_report(report)
    body = json.dumps(compact, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        write_text_lf(args.output, body)
        details_body = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        write_text_lf(args.output.with_name("release_details.json"), details_body)
        if not args.no_coverage:
            _, groups = read_corpus()
            cases = {
                suite: read_cases(suite) if (DATA / "eval" / f"{suite}.jsonl").exists() else []
                for suite in SUITES
            }
            serving_languages = tuple(report.get("development_composition", {}).keys()) or ("en", "vi")
            coverage_body = json.dumps(
                build_coverage_report(report, cases, groups, serving_languages),
                ensure_ascii=False, indent=2,
            ) + "\n"
            write_text_lf(DATA / "eval" / "reports" / "coverage.json", coverage_body)
        print(report["status"], report["gates"])
    else:
        print(body, end="")
    return int(report["status"] != "passed")


if __name__ == "__main__":
    raise SystemExit(main())
