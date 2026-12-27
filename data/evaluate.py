"""Score evidence in production excerpts without calling a language model."""
import argparse
import contextlib
import json
from collections import Counter
from math import sqrt
import random
import re
import sys
import unicodedata

from validate import DATA, LANGUAGES, SUITES, normalized, read_cases, read_corpus, validate_evaluation

_VIETNAMESE_ONLY_LETTERS = set(
    "ăâđêôơưĩũạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ"
)
_VIETNAMESE_HINT_WORDS = {
    "la", "bao", "nhieu", "khong", "cua", "toi", "minh", "gio",
    "hoc", "phi", "nao", "sao", "dang", "ky", "may",
}


def _plain_words(text: str) -> set[str]:
    folded = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    folded = "".join(ch for ch in folded if not unicodedata.combining(ch))
    return set(re.findall(r"[^\W_]+", folded))


def _fallback_find_sources(question: str, pages_by_lang: dict, search_fn):
    forced = "vi" if any(ch in _VIETNAMESE_ONLY_LETTERS for ch in question.casefold()) else None
    best_lang, best = None, []
    for lang in [forced] if forced else ["en", "vi"]:
        hits = search_fn(question, pages_by_lang[lang], limit=6)
        if hits and (not best or hits[0].score > best[0].score):
            best_lang, best = lang, hits
    if best_lang is None:
        vietnamese = forced or len(_plain_words(question) & _VIETNAMESE_HINT_WORDS) >= 2
        best_lang = "vi" if vietnamese else "en"
    return best_lang, best


def load_pages(corpus):
    parent = str(DATA.parent)
    if parent not in sys.path:
        sys.path.insert(0, parent)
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
    parent = str(DATA.parent)
    if parent not in sys.path:
        sys.path.insert(0, parent)
    from backend.search import search_pages
    try:
        import main as _main
    except ImportError:
        _main = None

    ordered = list(pages)
    if seed is not None:
        random.Random(seed).shuffle(ordered)
    by_language = {lang: [p for p in ordered if p.lang == lang] for lang in LANGUAGES}
    totals = {lang: Counter() for lang in sorted(LANGUAGES)}
    records = []
    scoped_pages = {lang: by_language[lang] for lang in languages}
    previous = _main.pages_by_lang if _main is not None else None
    # This benchmark uses workbook IDs. A prior in-process app startup can
    # otherwise inject synthetic guide titles that have no benchmark ID.
    # variations.py measures the initialized guide-aware application route.
    guides = getattr(_main, "year1_guides", None)
    if _main is not None:
        if guides is not None:
            _main.year1_guides = {}
        _main.pages_by_lang = scoped_pages
    try:
        for case in cases:
            lang, question = case["language"], case["question"]
            if lang in languages:
                if _main is not None:
                    actual, hits = _main.find_sources(question)
                else:
                    actual, hits = _fallback_find_sources(question, scoped_pages, search_pages)
            else:
                actual, hits = lang, search_pages(question, by_language[lang], limit=6)

            ranked = [(keys[(hit.page.lang, hit.page.title)], normalized(hit.excerpt)) for hit in hits]
            routed = actual == lang
            count = totals[lang]
            count["cases"] += 1
            count["language_mismatches"] += not routed
            negative = bool(ranked) and ranked[0][0] in case["hard_negatives"]
            is_critical = bool(case.get("critical"))
            is_answerable = case["answerability"] == "answerable"
            count["hard_negative_at_1"] += negative
            count["hard_negative_at_6"] += any(rid in case["hard_negatives"] for rid, _ in ranked)
            count["critical_negative_at_1"] += negative and is_critical
            count["answerable_critical_negative_at_1"] += negative and is_critical and is_answerable
            count["unanswerable_adjacent_topic_at_1"] += negative and is_critical and not is_answerable
            record = {"query_id": case["query_id"], "language": lang, "actual_language": actual,
                      "ranked_ids": [rid for rid, _ in ranked], "hard_negative_at_1": negative}
            if not is_answerable:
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
        if _main is not None:
            _main.pages_by_lang = previous
            if guides is not None:
                _main.year1_guides = guides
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
