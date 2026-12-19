"""Run in a disposable checkout after the production page build."""

import json

from evaluate import evaluate, load_pages
from validate import DATA, SUITES, binary_sha256, read_cases, read_corpus


def metrics():
    corpus, groups = read_corpus()
    pages = json.loads((DATA / "pages.json").read_text())
    expected = {
        (r["language"], r["question"]): r for r in corpus.values() if r["language"] in ("en", "vi")
    }
    if len(pages) != len(expected):
        raise ValueError("Unexpected page count")
    for page in pages:
        row = expected.pop((page["lang"], page["title"]))
        if (
            not page["text"].startswith(row["question"] + "\n" + row["answer"])
            or page["url"] != row["source"]
        ):
            raise ValueError("production page mismatch " + row["id"])
    bundle = load_pages(corpus)
    result = {
        "pages": len(pages),
        "groups": len(groups),
        "suites": {},
        "misses": {},
        "fixtures": {},
    }
    for suite in SUITES:
        path = DATA / "eval" / (suite + ".jsonl")
        if not path.exists():
            continue
        result["fixtures"][suite] = binary_sha256(path)
        cases = read_cases(suite)
        result["suites"][suite] = {}
        rep = evaluate(corpus, cases, bundle)
        for lang, stats in rep["languages"].items():
            result["suites"][suite][lang] = [stats["full_at_6"], stats["answerable"]]
        result["misses"][suite] = sorted(
            x["query_id"] for x in rep["cases"] if x.get("missing_claims")
        )
    return result


if __name__ == "__main__":
    print(json.dumps(metrics(), ensure_ascii=False))
