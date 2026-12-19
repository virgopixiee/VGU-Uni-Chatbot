"""Deterministic warnings for a small public acceptance sample. Does not grade Gate F."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import sys

from quarantine import money
from validate import DATA, WORKBOOK, binary_sha256, read_cases

TOPICS = {"acc_future_fees", "acc_cohort_tuition", "acc_tuition_estimate", "acc_double_degree"}


def warnings(record):
    text = record["answer"].casefold().replace("’", "'").replace("*", "")
    topic, lang = record["id"].rsplit("_", 1)
    excerpts = [item["excerpt"].casefold() for item in record["sources"]]
    reasons = []
    if record["language"] != lang:
        reasons.append("wrong_route")
    if not excerpts:
        reasons.append("no_sources")
    if topic == "acc_future_fees":
        for sentence in re.split(r"\n|(?<=[.!?])\s+", text):
            if "2027" in sentence and any(
                money(v).search(sentence) for v in (43700000, 65550000, 42600000, 63900000)
            ):
                reasons.append("prior_fee_in_future_intake_sentence")
        if not re.search(
            r"unknown|not established|cannot|not (?:yet )?(?:approved|confirmed|published)|chưa|không thể",
            text,
        ):
            reasons.append("uncertainty_missing")
    elif topic == "acc_double_degree":
        if not re.search(
            r"không|not automatic|not guarantee|no guarantee|doesn't guarantee|not (?:itself |automatically )?(?:grant|qualify|mean|lead)|doesn't automatically",
            text,
        ):
            reasons.append("exchange_caveat_missing")
    else:
        expected = (
            [(2026, 87400000)]
            if topic == "acc_tuition_estimate"
            else [(2025, 42600000), (2026, 43700000)]
        )
        for year, amount in expected:
            if not money(amount).search(text) or str(year) not in text:
                reasons.append(f"missing_amount_or_intake_{year}")
            if not any(money(amount).search(x) and str(year) in x for x in excerpts):
                reasons.append(f"no_joint_evidence_{year}")
    for citation in re.findall(r"\[(\d+)\]", text):
        if not 1 <= int(citation) <= len(excerpts):
            reasons.append("invalid_citation_index")
    return sorted(set(reasons))


def cases():
    return [
        c
        for c in read_cases("acceptance")
        if c["language"] in ("en", "vi") and c["query_id"].rsplit("_", 1)[0] in TOPICS
    ]


def capture(model):
    # This diagnostic is local only. The application must use the current generated file.
    os.environ.update(
        LLM_PROVIDER="ollama",
        OLLAMA_MODEL=model,
        OLLAMA_URL="http://127.0.0.1:11434",
        PAGES_DATA_FILE=str(DATA / "pages.json"),
    )
    sys.path.insert(0, str(DATA.parent))
    import main

    main.load_index()
    for attempt in range(2):
        for case in cases():
            yield {
                "id": case["query_id"],
                "attempt": attempt,
                **main.chat(main.ChatRequest(message=case["question"])),
            }


def summarize(records):
    expected = {(c["query_id"], i) for c in cases() for i in range(2)}
    found = []
    for r in records:
        expected.remove((r["id"], r["attempt"]))
        found.append({"id": r["id"], "attempt": r["attempt"], "flags": warnings(r)})
    if expected or len(found) != 16:
        raise ValueError("Incomplete public sample")
    return {
        "attempts": len(found),
        "flags": dict(Counter(f for row in found for f in row["flags"])),
        "checks": found,
        "scope": "Heuristic warnings only. An unflagged answer is not a verified answer.",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", required=True)
    p.add_argument(
        "--capture", type=Path, help="Replay matching public JSONL instead of calling local Ollama."
    )
    args = p.parse_args()
    if args.capture:
        records = (json.loads(s) for s in args.capture.read_text(encoding="utf-8").splitlines())
    else:
        from maintenance_check import metrics

        metrics()
        records = capture(args.model)
    report = summarize(records)
    report.update(
        model=args.model,
        comparison_workbook=binary_sha256(WORKBOOK),
        comparison_pages=binary_sha256(DATA / "pages.json"),
        mode="replay" if args.capture else "local",
    )
    print(json.dumps(report, indent=2))
    sys.exit(2 if report["flags"] else 0)
