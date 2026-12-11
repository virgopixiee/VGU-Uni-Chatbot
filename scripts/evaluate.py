"""Run the held-out EN/VI questions against the local FAQ implementation."""
import json
from collections import Counter
from pathlib import Path

import main
from backend.faq import normalized
from backend.llm import NO_INFO_MESSAGES


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def evaluate():
    if main.settings.provider != "faq":
        raise SystemExit("Run with LLM_PROVIDER=faq to evaluate offline.")
    main.load_index()
    if not main.pages:
        raise SystemExit("Build the index first with python scripts/build_pages.py.")
    folder = Path("data/processed/dataset_v4")
    docs = {doc["doc_id"]: doc for doc in read_jsonl(folder / "dataset_v4.jsonl")}
    titles = {normalized(page.title) for page in main.pages}
    counts = Counter()
    for case in read_jsonl(folder / "eval.jsonl"):
        if case["language"] not in main.pages_by_lang:
            counts["outside pilot language"] += 1
            continue
        question = case["question"]
        counts["duplicate title"] += normalized(question) in titles
        _, hits = main.find_sources(question)
        result = main.chat(main.ChatRequest(message=question))
        if case["gold"]:
            urls = {docs[item["doc_id"]]["provenance"]["source_url"] for item in case["gold"]}
            counts["answerable"] += 1
            counts["gold URL in top six"] += any(hit.page.url in urls for hit in hits)
            counts["gold URL in response"] += any(src["url"] in urls for src in result["sources"])
            counts["answerable returned answer"] += bool(result["sources"])
        else:
            counts["unanswerable"] += 1
            if result["sources"]:
                counts["unsupported answers"] += 1
            elif result["answer"] in NO_INFO_MESSAGES.values():
                counts["explicit refusals"] += 1
            else:
                counts["unanswerable clarification"] += 1
    for name, value in sorted(counts.items()):
        print(f"{name}: {value}")


if __name__ == "__main__":
    evaluate()
