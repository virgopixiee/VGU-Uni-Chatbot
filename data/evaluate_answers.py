"""Capture actual chatbot answers and aggregate independently reviewed grades."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from time import monotonic

import httpx

from validate import DATA, SUITES, WORKBOOK, binary_sha256, canonical_text_sha256, read_cases, write_text_lf


FOOTER_RE = re.compile(r"(?is)\*\*(?:Sources|Nguồn)\s*:?\*\*(.+)$")
URL_RE = re.compile(r'https?://[^\s<>")\]]+')


def extract_invalid_citations(answer_text, sources):
    """Return out-of-range [n] indices and ungrounded **Sources:**/**Nguồn:** URLs."""
    ids = [int(i) for i in re.findall(r"\[(\d+)\]", answer_text or "")]
    invalid = [i for i in ids if not 1 <= i <= len(sources)]
    match = FOOTER_RE.search(answer_text or "")
    if match:
        allowed = {s.get("url") for s in sources if isinstance(s, dict) and s.get("url")}
        for raw_url in URL_RE.findall(match.group(1)):
            cleaned = raw_url.rstrip(".,;:")
            if cleaned not in allowed:
                invalid.append(cleaned)
    return invalid


def capture(url, model, suite):
    cases = [case for case in read_cases(suite) if case["language"] in {"en", "vi"}]
    if not cases:
        raise ValueError("No serving-language cases to evaluate")
    records = []
    with httpx.Client(base_url=url, timeout=130, trust_env=False) as client:
        status = client.get("/api/status")
        status.raise_for_status()
        for case in cases:
            for attempt in range(1, 4 if case.get("critical") else 2):
                record = {"case_id": case["query_id"], "attempt": attempt,
                          "language": case["language"], "critical": bool(case.get("critical")),
                          "expected_behavior": case["expected_behavior"],
                          "rubric": {key: case.get(key) for key in
                                     ("must_include", "must_avoid", "reference_answer")}}
                start = monotonic()
                try:
                    response = client.post("/chat", json={"message": case["question"]})
                    response.raise_for_status()
                    body = response.json()
                    record.update(
                        answer=body["answer"],
                        sources=body["sources"],
                        actual_language=body["language"],
                        invalid_citations=extract_invalid_citations(body["answer"], body["sources"]),
                    )
                except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
                    record["error"] = type(error).__name__
                record["duration_ms"] = round(1000*(monotonic()-start))
                records.append(record)
    fixture_path = DATA / "eval" / f"{suite}.jsonl"
    return {"suite": suite, "model": model, "server_status": status.json(),
            "corpus_sha256": binary_sha256(WORKBOOK),
            "fixture_sha256": binary_sha256(fixture_path),
            "canonical_fixture_sha256": canonical_text_sha256(fixture_path),
            "records": records}


def summarize(report, grades):
    rubric = ("correct", "complete", "scope_correct", "behavior_correct", "critical_fabrication")
    keyed = {(g["case_id"], g["attempt"]): g for g in grades}
    if len(keyed) != len(grades):
        raise ValueError("Duplicate answer grades")
    counts = Counter()
    for record in report["records"]:
        counts["attempts"] += 1
        if "error" in record:
            counts["request_errors"] += 1
            continue
        grade = keyed.pop((record["case_id"], record["attempt"]), None)
        if grade is None:
            counts["ungraded"] += 1
            continue
        for field in rubric:
            if type(grade.get(field)) is not bool:
                raise ValueError(f"Grade requires boolean {field}")
        supported, total = grade["citations_supported"], grade["citations_total"]
        if (type(supported) is not int or type(total) is not int or not 0 <= supported <= total
                or supported + len(record["invalid_citations"]) > total):
            raise ValueError("Invalid citation grade")
        counts["graded"] += 1
        counts["citations_total"] += total
        counts["citations_supported"] += supported
        if record["expected_behavior"] == "answer":
            counts["answerable"] += 1
            counts["correct"] += grade["correct"]
            counts["complete"] += grade["complete"]
            if record["critical"]:
                counts["critical_answerable"] += 1
                counts["critical_correct"] += grade["correct"] and grade["scope_correct"]
        else:
            counts["nonanswerable"] += 1
            counts["correct_behavior"] += grade["behavior_correct"]
            if record["critical"]:
                counts["critical_wrong_behavior"] += not grade["behavior_correct"]
        counts["critical_fabrication"] += record["critical"] and grade["critical_fabrication"]
    if keyed:
        raise ValueError("Grades reference unknown or failed attempts")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--suite", choices=SUITES, default="acceptance")
    parser.add_argument("--model", help="Exact model configured on the server")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--capture", type=Path, help="Summarize a saved capture")
    parser.add_argument("--grades", type=Path, help="JSON array of reviewed grades")
    args = parser.parse_args()
    if args.capture and args.grades:
        result = summarize(json.loads(args.capture.read_text()), json.loads(args.grades.read_text()))
    elif args.capture or args.grades:
        parser.error("--capture and --grades must be used together")
    else:
        try:
            result = capture(args.url, args.model, args.suite)
        except (httpx.HTTPError, ValueError) as error:
            parser.exit(1, f"Answer evaluation unavailable: {error}\n")
    report = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        write_text_lf(args.output, report)
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
