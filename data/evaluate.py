"""Score evidence in production excerpts without calling a language model."""
import argparse
import contextlib
import json
from collections import Counter
from math import sqrt
import random
import sys

from validate import DATA, LANGUAGES, SUITES, normalized, read_cases, read_corpus, validate_evaluation


def load_pages(corpus):
    sys.path.insert(0, str(DATA.parent))
    from backend.pages import deserialize_pages
    from scripts import build_pages

    directory, languages = build_pages.CURATED_DIR, build_pages.LANGS
    build_pages.CURATED_DIR = DATA / "curated"
    build_pages.LANGS = tuple(sorted(LANGUAGES))
    try:
        with contextlib.redirect_stdout(sys.stderr):
            pages = deserialize_pages(build_pages.sheet_pages())
    finally:
        build_pages.CURATED_DIR, build_pages.LANGS = directory, languages
    keys = {(row["language"], row["question"].strip()): rid for rid, row in corpus.items()}
    if len(pages) != len(corpus) or {(p.lang, p.title) for p in pages} != set(keys):
        raise ValueError("Production loader lost or duplicated workbook rows")
    return pages, keys, languages


def spans_match(spans, excerpt):
    return all(normalized(span["text"]) in excerpt for span in spans)


def claim_matches(claims, ranked):
    return [any(doc_id == item["doc_id"] and spans_match(item["spans"], excerpt)
                for item in claim["alternatives"] for doc_id, excerpt in ranked)
            for claim in claims]


def wilson(n, total):
    if not total:
        return None
    z = 1.959964
    p = n / total
    d = 1 + z*z/total
    center = (p + z*z/(2*total)) / d
    radius = z * sqrt(p*(1-p)/total + z*z/(4*total*total)) / d
    return [round(max(0, center-radius), 5), round(min(1, center+radius), 5)]


def evaluate(corpus, cases, bundle=None, seed=None, details=True):
    pages, keys, languages = bundle or load_pages(corpus)
    import main
    from backend.search import search_pages

    ordered = list(pages)
    if seed is not None:
        random.Random(seed).shuffle(ordered)
    by_language = {lang: [p for p in ordered if p.lang == lang] for lang in LANGUAGES}
    totals = {lang: Counter() for lang in sorted(LANGUAGES)}
    records = []
    previous = main.pages_by_lang
    main.pages_by_lang = {lang: by_language[lang] for lang in languages}
    try:
        for case in cases:
            lang, question = case["language"], case["question"]
            if lang in languages:
                actual, hits = main.find_sources(question)
            else:
                actual, hits = lang, search_pages(question, by_language[lang], limit=6)

            ranked = [(keys[(hit.page.lang, hit.page.title)], normalized(hit.excerpt)) for hit in hits]
            routed = actual == lang
            count = totals[lang]
            count["cases"] += 1
            count["language_mismatches"] += not routed
            negative = bool(ranked) and ranked[0][0] in case["hard_negatives"]
            count["hard_negative_at_1"] += negative
            count["hard_negative_at_6"] += any(rid in case["hard_negatives"] for rid, _ in ranked)
            count["critical_negative_at_1"] += negative and bool(case.get("critical"))
            record = {"query_id": case["query_id"], "language": lang, "actual_language": actual,
                      "ranked_ids": [rid for rid, _ in ranked], "hard_negative_at_1": negative}
            if case["answerability"] == "unanswerable":
                count["unanswerable"] += 1
                count["unanswerable_with_results"] += bool(ranked)
            else:
                count["answerable"] += 1
                claims = case.get("claims", [
                    {"id": f"{item['doc_id']}:{index}",
                     "alternatives": [{"doc_id": item["doc_id"], "spans": [span]}]}
                    for item in case["gold"] for index, span in enumerate(item["spans"])
                ])
                for k in (1, 3, 6):
                    matches = claim_matches(claims, ranked[:k]) if routed else [False]*len(claims)
                    count[f"full_at_{k}"] += all(matches)
                    count[f"any_at_{k}"] += any(matches)
                if len(claims) == 1:
                    count["single_fact"] += 1
                    count["single_fact_at_1"] += all(claim_matches(claims, ranked[:1])) and routed
                if case.get("critical"):
                    count["critical_answerable"] += 1
                    count["critical_full_at_6"] += all(matches)
                legacy = [routed and any(normalized(span["text"]) in excerpt for _, excerpt in ranked)
                          for item in case["gold"] for span in item["spans"]]
                count["all_spans_at_6"] += all(legacy)
                count["any_span_at_6"] += any(legacy)
                record["missing_claims"] = [claim["id"] for claim, matched in zip(claims, matches) if not matched]
                record["critical"] = bool(case.get("critical"))
            if details:
                records.append(record)
    finally:
        main.pages_by_lang = previous
    return {"languages": totals, "cases": records,
            "full_at_6_wilson_95": {lang: wilson(n["full_at_6"], n["answerable"]) for lang, n in totals.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=SUITES, default="acceptance")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--minimum", type=float)
    args = parser.parse_args()
    if args.minimum is not None and not 0 <= args.minimum <= 1:
        parser.error("--minimum must be between 0 and 1")
    corpus, groups = read_corpus()
    validate_evaluation(corpus, groups)
    bundle = load_pages(corpus)
    result = {}
    passed = True
    for suite in SUITES if args.all else (args.suite,):
        path = DATA / "eval" / f"{suite}.jsonl"
        cases = read_cases(suite) if path.exists() else []
        report = evaluate(corpus, cases, bundle) if cases else {"status": "unmeasured"}
        result[suite] = report
        if args.minimum is not None:
            passed &= bool(cases) and all(
                n["answerable"] and n["full_at_6"]/n["answerable"] >= args.minimum
                for lang, n in report["languages"].items() if lang in bundle[2])
        if not args.json:
            print(suite)
            if cases:
                for lang, n in report["languages"].items():
                    print(f"  {lang}: {n['full_at_6']}/{n['answerable']} complete at 6")
            else:
                print("  unmeasured")
    if args.json:
        print(json.dumps(result if args.all else result[args.suite], ensure_ascii=False, indent=2))
    return int(not passed)


if __name__ == "__main__":
    raise SystemExit(main())
