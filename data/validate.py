"""Check the serving workbook and its evaluation fixture without a model."""

import argparse
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import unicodedata
from urllib.parse import urlsplit

from openpyxl import load_workbook


DATA = Path(__file__).resolve().parent
WORKBOOK = DATA / "curated" / "knowledge_base_v4.xlsx"
LANGUAGES = {"vi", "en", "de"}
CORE_FIELDS = {"id", "category", "language", "question", "answer", "source"}
STATUSES = {"VERIFIED", "CONDITIONAL", "ESTIMATED"}
SUITES = ("eval", "acceptance", "development", "holdout")


def binary_sha256(path: Path) -> str:
    """Return lowercase SHA-256 hex digest of raw file bytes."""
    return sha256(Path(path).read_bytes()).hexdigest()


def canonical_text_sha256(path: Path) -> str:
    """Return lowercase SHA-256 hex digest of UTF-8 text normalized to LF line endings."""
    text = Path(path).read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
    return sha256(text.encode("utf-8")).hexdigest()


def write_text_lf(path: Path, text: str) -> None:
    """Write UTF-8 text with explicit LF newlines."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text.replace("\r\n", "\n").replace("\r", "\n"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def normalized(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return " ".join("".join(ch if ch.isalnum() else " " for ch in text).split())


def read_corpus(path=None):
    book = path or WORKBOOK
    supported = {".xlsx", ".csv", ".md", ".txt"}
    inputs = [
        p for p in book.parent.rglob("*")
        if p.is_file() and p.suffix.lower() in supported and not p.name.startswith("~$")
    ]
    require(inputs == [book], "Expected one serving dataset in data/curated.")
    workbook = load_workbook(book, read_only=True)
    try:
        require(workbook.sheetnames == ["Sheet1"], "Expected one serving sheet named Sheet1.")
        cells = iter(workbook["Sheet1"].iter_rows())
        headers = tuple(cell.value for cell in next(cells))
        extra_fields = {
            "group_id", "record_type", "verification_status", "year", "status",
            "last_verified", "last_reviewed", "review_evidence", "applicable_scope",
        }
        require(CORE_FIELDS | extra_fields <= set(headers), "Missing corpus columns.")
        require(len(headers) == len(set(headers)), "Duplicate corpus column names.")
        corpus = {}
        groups = defaultdict(list)
        titles = set()
        for cell_row in cells:
            values = tuple(cell.value for cell in cell_row)
            if all(value is None for value in values):
                continue
            require(all(cell.data_type not in {"f", "e"} for cell in cell_row),
                    f"Formula or Excel error in row {cell_row[0].row}.")
            row = dict(zip(headers, values))
            row_id = row["id"]
            required_text = CORE_FIELDS | {"group_id", "record_type", "verification_status"}
            require(all(isinstance(row[k], str) and row[k].strip() for k in required_text),
                    f"Missing required text in {row_id}.")
            require(row_id not in corpus, f"Duplicate row {row_id}.")
            require(row["record_type"] in {"kb_faq", "corpus_section"},
                    f"Unexpected serving record type for {row_id}.")
            title_key = (row["language"], normalized(row["question"]))
            require(title_key not in titles, f"Duplicate serving question in {row_id}.")
            titles.add(title_key)
            verification = row["verification_status"]
            require(verification in STATUSES, f"Unknown verification status for {row_id}.")
            require((row["status"] == "needs_confirmation") == (verification == "CONDITIONAL"),
                    f"Conditional status does not match the build marker for {row_id}.")
            require(bool(row["last_reviewed"]) == bool(row["review_evidence"]),
                    f"Review date and evidence must appear together for {row_id}.")
            require(not row["year"] or bool(row["applicable_scope"]),
                    f"Missing scope for dated claim {row_id}.")
            for field in ("last_verified", "last_reviewed"):
                if row[field]:
                    require(date.fromisoformat(str(row[field])).isoformat() == str(row[field]),
                            f"Invalid ISO review date in {field} for {row_id}.")
            for field in ("source", "secondary_source"):
                if row.get(field):
                    url = urlsplit(row[field])
                    require(url.scheme == "https" and bool(url.hostname)
                            and not url.username and not url.password,
                            f"Invalid {field} for {row_id}.")
            groups[row["group_id"]].append(row)
            corpus[row_id] = row
        for group, translations in groups.items():
            require(len(translations) == len(LANGUAGES)
                    and {row["language"] for row in translations} == LANGUAGES,
                    f"Expected one row per language in {group}.")
            for field in ("category", "year", "record_type", "verification_status",
                          "last_reviewed", "applicable_scope"):
                require(len({row[field] for row in translations}) == 1,
                        f"Translations disagree on {field} in {group}.")
        require(bool(corpus), "The serving workbook contains no rows.")
        return corpus, groups
    finally:
        workbook.close()


def read_cases(suite):
    with (DATA / "eval" / f"{suite}.jsonl").open(encoding="utf-8") as fixture:
        return [json.loads(line) for line in fixture]


def validate_evaluation(corpus, groups):
    # Quarantined evidence still counts in the original evaluation denominator.
    # Validate its original exact offsets only after verifying the entire projection.
    # Retrieval itself always reads the actual served rows.
    reference = corpus
    manifest = DATA / "maintenance" / "current.json"
    if manifest.exists():
        from quarantine import projected_reference
        reference = projected_reference(corpus, json.loads(manifest.read_text(encoding="utf-8")))
    serving_questions = {normalized(row["question"]) for row in corpus.values()}
    seen_queries = set()
    seen_questions = set()
    counts = {}
    for suite in SUITES:
        if suite in {"development", "holdout"} and not (DATA / "eval" / f"{suite}.jsonl").exists():
            continue
        cases = read_cases(suite)
        require(bool(cases) or suite == "holdout", f"The {suite} fixture is empty.")
        span_count = 0
        scenarios = defaultdict(list)
        for case in cases:
            query_id = case["query_id"]
            require(query_id not in seen_queries, f"Duplicate evaluation case {query_id}.")
            seen_queries.add(query_id)
            language = case["language"]
            require(language in LANGUAGES, f"Unknown evaluation language for {query_id}.")
            question = normalized(case["question"])
            require(question not in serving_questions,
                    f"Evaluation question appears in serving data: {query_id}.")
            key = (language, question)
            require(key not in seen_questions, f"Duplicate evaluation question in {query_id}.")
            seen_questions.add(key)
            answerable = case["answerability"] == "answerable"
            require(case["answerability"] in {"answerable", "unanswerable"}
                    and case["expected_behavior"] in ({"answer"} if answerable else {"abstain", "clarify"})
                    and bool(case["gold"]) == answerable
                    and bool(case["acceptable_groups"]) == answerable,
                    f"Answerability or evidence labels disagree for {query_id}.")
            require(bool(case["reference_answer"].strip()), f"Empty reference answer for {query_id}.")
            require(set(case["acceptable_groups"]) <= groups.keys(),
                    f"Unknown acceptable group in {query_id}.")
            if suite == "acceptance":
                require(case["hard_negatives"] and case["scenario_id"] and case["topic"]
                        and isinstance(case["critical"], bool)
                        and case["must_include"] and case["must_avoid"],
                        f"Incomplete acceptance rubric for {query_id}.")
                scenarios[case["scenario_id"]].append(case)
            for negative in case["hard_negatives"]:
                require(negative in corpus and corpus[negative]["language"] == language,
                        f"Invalid hard negative {negative} for {query_id}.")
                require(corpus[negative]["group_id"] not in case["acceptable_groups"],
                        f"Hard negative {negative} belongs to an acceptable group for {query_id}.")
            for evidence in case["gold"]:
                validate_item(evidence, reference, case)
                span_count += len(evidence["spans"])
            if "claims" in case:
                require(bool(case["claims"]) == answerable, f"Invalid claim count in {query_id}.")
                require(len({claim["id"] for claim in case["claims"]}) == len(case["claims"]),
                        f"Duplicate claim IDs in {query_id}.")
                for claim in case["claims"]:
                    require(bool(claim["alternatives"]), f"Unsupported claim in {query_id}.")
                    for evidence in claim["alternatives"]:
                        validate_item(evidence, reference, case)
        for scenario, translations in scenarios.items():
            require(Counter(case["language"] for case in translations) == dict.fromkeys(LANGUAGES, 1),
                    f"Expected exactly one case per language in {scenario}.")
            for field in ("topic", "critical", "answerability", "query_type"):
                require(len({case[field] for case in translations}) == 1,
                        f"Scenario translations disagree on {field} in {scenario}.")
        counts[suite] = len(cases), span_count
    return counts


def find_span_occurrences(answer: str, text: str) -> list[tuple[int, int]]:
    """Return all exact (start, end) occurrences of text within answer."""
    if not text or not answer:
        return []
    occurrences: list[tuple[int, int]] = []
    pos = 0
    while True:
        idx = answer.find(text, pos)
        if idx == -1:
            break
        occurrences.append((idx, idx + len(text)))
        pos = idx + 1
    return occurrences


def has_ambiguous_span_match(answer: str, span: dict) -> bool:
    """Return True if span['text'] occurs >1 time in answer without unique disambiguation."""
    text = span.get("text", "")
    occurrences = find_span_occurrences(answer, text)
    if len(occurrences) <= 1:
        return False
    if span.get("disambiguated") is True:
        return False
    prefix = span.get("prefix") or ""
    suffix = span.get("suffix") or ""
    if prefix or suffix:
        start = span.get("start")
        end = span.get("end")
        bounded = [
            (s, e)
            for s, e in occurrences
            if (not prefix or answer[max(0, s - len(prefix)):s] == prefix)
            and (not suffix or answer[e:e + len(suffix)] == suffix)
        ]
        if len(bounded) == 1 and bounded[0] == (start, end):
            return False
    return True


def find_ambiguous_spans(corpus, suites=("eval", "acceptance", "development", "cross_year_live_audit", "holdout")):
    """Collect spans in evaluation fixtures whose text matches >1 location in the row answer."""
    ambiguous = []
    for suite in suites:
        path = DATA / "eval" / f"{suite}.jsonl"
        if not path.exists():
            continue
        for case in read_cases(suite):
            qid = case["query_id"]
            items = list(case.get("gold", []))
            for claim in case.get("claims", []):
                items.extend(claim.get("alternatives", []))
            for evidence in items:
                row = corpus.get(evidence.get("doc_id"))
                if not row:
                    continue
                for span in evidence.get("spans", []):
                    if has_ambiguous_span_match(row["answer"], span):
                        ambiguous.append(f"{suite}:{qid}:{row['id']}:{span['text']}")
    return ambiguous


def validate_item(evidence, corpus, case):
    row = corpus.get(evidence["doc_id"])
    qid = case["query_id"]
    require(row and row["language"] == case["language"] and evidence["spans"]
            and row["group_id"] in case["acceptable_groups"], f"Invalid evidence record in {qid}.")
    for span in evidence["spans"]:
        start, end = span["start"], span["end"]
        answer = row["answer"]
        require(isinstance(start, int) and isinstance(end, int) and 0 <= start < end <= len(answer)
                and answer[start:end] == span["text"] and normalized(span["text"]),
                f"Evidence span does not match {row['id']} in {qid}.")


def strict_issues(rows, groups):
    from quality import quality_issues, validate_claim_state
    issues = quality_issues(rows, groups)
    claim_issues = validate_claim_state(rows, DATA / "eval" / "claim_state.jsonl")
    for kind, entries in claim_issues.items():
        issues.setdefault(kind, []).extend(entries)
    return issues


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--check-ambiguous-spans", action="store_true")
    args = parser.parse_args()
    rows, translation_groups = read_corpus()
    counts = validate_evaluation(rows, translation_groups)
    print(f"Validated {len(rows)} corpus rows and {len(translation_groups)} translation groups.")
    for name, (cases, spans) in counts.items():
        print(f"{name}: {cases} cases, {spans} exact evidence spans")
    reviewed = sum(bool(row["review_evidence"]) for row in rows.values())
    print(f"Review evidence: {reviewed}/{len(rows)} rows")
    issues = strict_issues(rows, translation_groups)
    for outcome, records in sorted(issues.items()):
        print(f"{outcome}: {len(records)} ({', '.join(records[:4])})")
    ambiguous = find_ambiguous_spans(rows) if args.check_ambiguous_spans else []
    if args.check_ambiguous_spans:
        print(f"ambiguous_span_match: {len(ambiguous)} ({', '.join(ambiguous[:4])})")
    raise SystemExit(int((args.strict and bool(issues)) or (args.check_ambiguous_spans and bool(ambiguous))))
