"""Run data release gates and produce a machine-readable scorecard."""
import argparse
from collections import Counter, defaultdict
from datetime import date, timedelta
from hashlib import sha256
import json
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path

from evaluate import evaluate, load_pages
from validate import normalized, DATA, SUITES, WORKBOOK, read_corpus, read_cases, strict_issues, validate_evaluation


def meets(n, numerator, denominator, target):
    return n[denominator] > 0 and n[numerator]/n[denominator] >= target


def retrieval_gate(report, language):
    n = report["languages"][language]
    serving = language != "de"
    return all((
        meets(n, "full_at_6", "answerable", .95 if serving else .90),
        meets(n, "any_at_6", "answerable", .99 if serving else .95),
        meets(n, "critical_full_at_6", "critical_answerable", 1 if serving else .95),
        meets(n, "single_fact_at_1", "single_fact", .90 if serving else .85),
        not serving or (n["cases"] - n["language_mismatches"])/max(1, n["cases"]) >= .99,
        n["critical_negative_at_1"] == 0,
    ))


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


def release(capture_path=None, grades_path=None):
    corpus, groups = read_corpus()
    validate_evaluation(corpus, groups)
    bundle = load_pages(corpus)
    issues = strict_issues(corpus, groups)
    fixtures = {suite: DATA/"eval"/f"{suite}.jsonl" for suite in SUITES}
    cases = {k: read_cases(k) if p.exists() else [] for k, p in fixtures.items()}
    measured = {suite: evaluate(corpus, rows, bundle) for suite, rows in cases.items() if rows}
    benchmark = [case for suite in cases.values() for case in suite]
    order = evaluate(corpus, benchmark, bundle)
    native_critical = {r["query_id"] for r in order["cases"]
                       if r.get("critical") and r.get("missing_claims") == []}
    spread = {l: 0.0 for l in order["languages"]}
    critical_order_sensitive = set()
    for seed in range(20):
        report = evaluate(corpus, benchmark, bundle, seed)
        for lang, n in report["languages"].items():
            drift = abs(n["full_at_6"] - order["languages"][lang]["full_at_6"])/max(1,n["answerable"])
            spread[lang] = max(spread[lang], drift)
        critical_order_sensitive.update(r["query_id"] for r in report["cases"]
                                        if r["query_id"] in native_critical and r.get("missing_claims"))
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
    holdout_population = all(
        sum(c["language"] == lang and c["answerability"] == "answerable" for c in holdout) >= 150
        and sum(c["language"] == lang and c["answerability"] == "unanswerable" for c in holdout) >= 50
        and sum(c["language"] == lang and c["answerability"] == "answerable" and c.get("critical") for c in holdout) >= 60
        and sum(c["language"] == lang and c["answerability"] == "unanswerable" and c.get("critical") for c in holdout) >= 25
        for lang in bundle[2])
    holdout_attestation = DATA/"eval/holdout-review.json"
    fixture_digest = lambda p: sha256(p.read_bytes()).hexdigest()
    workbook_hash = fixture_digest(WORKBOOK)
    attestation = json.loads(holdout_attestation.read_text()) if holdout_attestation.exists() else {}
    independent = (holdout_population and bool(attestation.get("reviewer"))
                   and attestation.get("workbook_sha256") == workbook_hash
                   and attestation.get("fixture_sha256") == fixture_digest(fixtures["holdout"]))
    metrics = {lang: retrieval_gate(measured.get("holdout", measured["acceptance"])
                                    if lang != "de" else measured["acceptance"], lang)
               for lang in order["languages"]}
    structural_keys = {"metadata_schema", "metadata_values", "duplicate_answer", "duplicate_intent",
                       "malformed_text", "related_groups", "metadata_json"}
    freshness_keys = {"overdue", "review_schedule", "temporal_scope", "misleading_multi_year",
                      "scope_not_in_answer", "date_order", "invalid_date"}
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
        source_report, workbook_hash, fixture_digest(anchors_path) if anchors_path.exists() else None)
    critical_by_url = defaultdict(set)
    for row in corpus.values():
        gid = row["group_id"]
        if gid not in critical_groups:
            continue
        urls = [row[field] for field in ("source", "secondary_source") if row.get(field)]
        urls.extend(claim["url"] for claim in json.loads(row.get("claim_evidence") or "[]") if claim.get("url"))
        for url in urls:
            critical_by_url[url].add(gid)
    source_rows = {row["url"]: row for row in source_report.get("sources", [])}
    manual_path = DATA / "eval/reports/manual_source_checks.json"
    manual_records = json.loads(manual_path.read_text()) if manual_path.exists() else {}
    manual = accepted_manual_sources(manual_records, workbook_hash, critical_by_url, source_rows)
    critical_sources = set(critical_by_url)
    unresolved_critical_urls = sorted(critical_sources - manual - {
        row["url"] for row in source_rows.values()
        if row["state"] == "accessible" and not row.get("changed") and row.get("checked_anchors")
    })
    sources_ok = source_current and not unresolved_critical_urls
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
    answers = answer_gate(capture_path, grades_path, workbook_hash,
                          fixture_digest(fixtures["holdout"]) if fixtures["holdout"].exists() else None)
    translations = attestation.get("critical_translation_groups") or []
    independent_assurance = independent and critical_groups <= set(translations)
    gates = {"A_structure": structure, "B_factual_integrity": review,
             "C_freshness": freshness and sources_ok,
             "D_coverage": coverage_ok and composition and frontend_ids == frontend_passes and not overlap,
             "E_retrieval": all(metrics.values()) and stable and holdout_population and all(
                 meets(multi_document["holdout"][lang], "complete", "total", .90) for lang in bundle[2]),
             "F_generated_answers": answers["status"] == "passed",
             "G_independent_assurance": independent_assurance}
    data_gates = tuple(gates)[:5]
    score_components = {
        "structure": 10 + 5 * structure,
        "claims": 10 * provenance["structured_groups"]/len(groups)
                  * (1 - len(issues.get("claim_provenance", []))/len(corpus)),
        "reviewed_critical": 8 * sum(bool(r.get("source_checked_at")) for r in corpus.values()
                                    if r["group_id"] in critical_groups)
                                 / max(1, 3 * len(critical_groups)),
        "translation_assurance": 7 * len(critical_groups & set(translations))/max(1,len(critical_groups))
                                 if independent else 0,
        "scheduling": 5 * (1 - len(issues.get("review_schedule", []))/len(corpus)),
        "applicability": 5 * applicability_fraction(issues, len(corpus)),
        "source_monitoring": 5 * (1-len(unresolved_critical_urls)/max(1,len(critical_sources))) if source_current else 0,
        "student_workflows": 7 * sum(coverage[g,l] >= (1 if l=="de" else 2) for g in groups
                                     for l in order["languages"])/(3*len(groups)),
        "critical_boundaries": 5 * sum(n["critical_groups_with_three_boundary_cases"] for n in counts.values())
                                  / max(1,2*len(critical_groups)),
        "frontend": 3 * len(frontend_passes)/len(frontend_ids),
        "benchmark": 6 * sum(min(1,n["cross_hop"]/50) + min(1,n["unsupported"]/75)
                             for n in counts.values())/4,
        "scoring_integrity": 4 * sum("claims" in case for case in benchmark)/max(1,len(benchmark)),
        "independence": 5 * independent,
        "retrieval": 7 * sum(metrics.values())/len(metrics) if holdout_population else 0,
        "stability": 3 * stable,
        "generated_answer_evidence": 5 * gates["F_generated_answers"],
    }
    return {"workbook_sha256": workbook_hash,
            "hashes": {k: fixture_digest(p) for k,p in fixtures.items() if p.exists()},
            "rows": len(corpus), "groups": len(groups), "reviewed_rows": sum(bool(r["review_evidence"]) for r in corpus.values()),
            "status": "passed" if all(gates.values()) else "blocked", "gates": gates,
            "end_to_end": answers, "independent_holdout": independent,
            "data_readiness": all(gates[k] for k in data_gates),
            "source_audit_matches_workbook": source_current,
            "source_review_coverage": provenance,
            "rubric_version": 2,
            "manual_source_checks_accepted": sorted(manual),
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
            "critical_order_sensitive_cases": sorted(critical_order_sensitive), "suites": measured}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--grades", type=Path)
    args = parser.parse_args()
    if bool(args.capture) != bool(args.grades):
        parser.error("--capture and --grades must be used together")
    report = release(args.capture, args.grades)
    body = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(body, encoding="utf-8")
        print(report["status"], report["gates"])
    else:
        print(body, end="")
    return int(report["status"] != "passed")


if __name__ == "__main__":
    raise SystemExit(main())
