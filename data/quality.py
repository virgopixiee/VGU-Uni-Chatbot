"""Deterministic corpus quality checks used by the release gate."""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
import json
import re
from urllib.parse import urlsplit

from validate import normalized

FIELDS = ("intent", "risk_level", "scope_type", "valid_from", "valid_until",
          "review_due", "source_title", "source_locator", "source_checked_at",
          "claim_evidence", "related_groups", "calculation")
SCOPE_TYPES = {"intake", "academic_year", "regulation", "historical", "service", "evergreen"}
RISKS = {"critical", "standard", "informational"}
MARKUP = re.compile(r"<(?:/?(?:div|script|style|p|a|span|iframe|table)\b)[^>]*>", re.I)


def parse_date(value):
    if value is None or value == "":
        return None
    result = date.fromisoformat(value)
    if result.isoformat() != value:
        raise ValueError("Expected an ISO date")
    return result


def review_interval(row, today):
    end = parse_date(row.get("valid_until"))
    start = parse_date(row.get("valid_from"))
    scope = row.get("scope_type")
    if scope == "historical" or (end and end < today):
        return 180
    if row["category"] == "admission" and start and end and start <= today <= end:
        return 7
    if scope == "intake" and row["category"] in {"admission", "tuition", "scholarship", "english_requirement"}:
        return 30
    if scope == "service":
        return 60
    if scope == "regulation" or row["category"] == "curriculum":
        return 90
    return 180


def calculation_valid(entry):
    try:
        operands = [Decimal(str(value)) for value in entry["operands"]]
        if len(operands) != 2 or not all(value.is_finite() for value in operands):
            return False
        a, b = operands
        operation = entry["operation"]
        result = a * b if operation == "multiply" else a - b if operation == "subtract" else None
        return result is not None and result == Decimal(str(entry["result"])) and bool(entry["unit"]) and bool(entry["assumptions"])
    except (KeyError, InvalidOperation, TypeError):
        return False


def contains_anchor(text, anchor):
    return f" {normalized(anchor)} " in f" {normalized(text)} "


def contains_integer(text, amount):
    pattern = r"(?<![\d.,])(?:\d{1,3}(?:[., \u00a0]\d{3})+|\d+)(?!\d|[.,]\d)"
    return any(int(re.sub(r"\D", "", value)) == amount for value in re.findall(pattern, text))


def contains_decimal(text, amount):
    pattern = r"(?<![\d.,])\d+[.,]\d+(?!\d|[.,]\d)"
    expected = Decimal(str(amount))
    return any(Decimal(value.replace(",", ".")) == expected for value in re.findall(pattern, text))


def scoped_claim_issues(corpus):
    issues = defaultdict(list)
    facts = defaultdict(dict)
    calculations = []
    for rid, row in corpus.items():
        try:
            claims = json.loads(row.get("claim_evidence") or "[]")
            if not isinstance(claims, list):
                continue
            for claim in claims:
                if not isinstance(claim, dict) or not isinstance(claim.get("claim_id"), str) or not claim["claim_id"]:
                    continue
                anchor = claim.get("answer_anchor")
                value = claim.get("value")
                if not isinstance(anchor, str) or not normalized(anchor) or not contains_anchor(row["answer"], anchor):
                    issues["claim_answer_mismatch"].append(rid)
                if type(value) is int and not (isinstance(anchor, str) and contains_integer(anchor, value)) and not (
                        value == 3 and isinstance(anchor, str) and normalized(anchor) in {"three days", "ba ngày", "drei tagen"}):
                    issues["claim_numeric_mismatch"].append(rid)
                if type(value) is float and not (isinstance(anchor, str) and contains_decimal(anchor, value)):
                    issues["claim_numeric_mismatch"].append(rid)
                facts[claim["claim_id"]][rid] = (value, claim.get("unit"))
            if row.get("calculation"):
                entry = json.loads(row["calculation"])
                if calculation_valid(entry):
                    calculations.append((rid, row, entry))
        except (ValueError, TypeError, AttributeError):
            continue
    for claim_id, entries in facts.items():
        if len({json.dumps(entry, sort_keys=True) for entry in entries.values()}) != 1:
            issues["conflicting_claims"].append(claim_id)
    for rid, row, entry in calculations:
        result = Decimal(str(entry["result"]))
        if result == result.to_integral_value() and not contains_integer(row["answer"], int(result)):
            issues["calculation_answer_mismatch"].append(rid)
        key = entry.get("operand_claim")
        if key and not any(str(value) == str(entry["operands"][0])
                           for value, _ in facts.get(key, {}).values()):
            issues["calculation_operand_mismatch"].append(rid)
    return issues


def claim_source_allowed(row, url):
    if url in (row.get("source"), row.get("secondary_source")):
        return True
    if not isinstance(url, str):
        return False
    links = {match.rstrip(".,)") for match in re.findall(r'https://[^\s<>"]+', row["answer"])}
    try:
        parsed = urlsplit(url)
        host = parsed.hostname or ""
    except ValueError:
        return False
    if parsed.scheme != "https" or parsed.username or parsed.password:
        return False
    official = any(host == domain or host.endswith("." + domain)
                   for domain in ("vgu.edu.vn", "frankfurt-university.de"))
    return official and url in links


def quality_issues(corpus, groups, today=None):
    today = today or date.today()
    issues = defaultdict(list)
    answers = {}
    intents = {}
    for rid, row in corpus.items():
        def issue(kind):
            issues[kind].append(rid)

        key = (row["language"], normalized(row["answer"]))
        if key in answers:
            issue("duplicate_answer")
        answers[key] = rid
        if MARKUP.search(row["answer"]) or "\ufffd" in row["answer"]:
            issue("malformed_text")
        if not all(field in row for field in FIELDS):
            issue("metadata_schema")
        if not row.get("intent") or row.get("risk_level") not in RISKS or row.get("scope_type") not in SCOPE_TYPES:
            issue("metadata_values")
        try:
            dates = {field: parse_date(row.get(field)) for field in
                     ("valid_from", "valid_until", "review_due", "source_checked_at")}
            start, end, due, checked = dates.values()
            if start and end and start > end or checked and checked > today:
                issue("date_order")
            if not checked or not due or not checked <= due <= checked + timedelta(days=review_interval(row, checked)):
                issue("review_schedule")
            elif due < today:
                issue("overdue")
        except (TypeError, ValueError):
            issue("invalid_date")
        try:
            related = json.loads(row.get("related_groups") or "[]")
            if not isinstance(related, list) or any(not isinstance(g, str) or g not in groups or g == row["group_id"] for g in related):
                issue("related_groups")
            claims = json.loads(row.get("claim_evidence") or "[]")
            if (not isinstance(claims, list) or not claims or not row.get("source_title")
                    or not row.get("source_locator") or not row.get("source_checked_at")
                    or any(not isinstance(c, dict) or not c.get("claim")
                           or not c.get("locator") or not c.get("url")
                           or not claim_source_allowed(row, c["url"])
                           for c in claims)):
                issue("claim_provenance")
            if row.get("calculation") and not calculation_valid(json.loads(row["calculation"])):
                issue("calculation")
        except (TypeError, ValueError):
            issue("metadata_json")
        if row.get("scope_type") in {"intake", "historical", "academic_year", "regulation"}:
            if not row.get("applicable_scope"):
                issue("temporal_scope")
            if row.get("year") and str(row["year"]) not in row["answer"]:
                issue("scope_not_in_answer")
    for kind, entries in scoped_claim_issues(corpus).items():
        issues[kind].extend(entries)
    for gid, rows in groups.items():
        intent = rows[0].get("intent")
        if intent and intent in intents:
            issues["duplicate_intent"].append(f"{intents[intent]}:{gid}")
        intents[intent] = gid
        for original in rows:
            row = corpus[original["id"]]
            years = set(re.findall(r"\b20\d{2}\b", row.get("applicable_scope") or ""))
            if row.get("year") and len(years) > 1 and "cohorts" in row["applicable_scope"].lower():
                issues["misleading_multi_year"].append(row["id"])

        for field in ("intent", "risk_level", "scope_type", "valid_from", "valid_until", "calculation"):
            if len({r.get(field) for r in rows}) > 1:
                issues["translation_metadata"].append(f"{gid}:{field}")
        claim_signatures = []
        for original in rows:
            row = corpus[original["id"]]
            try:
                claims = json.loads(row.get("claim_evidence") or "[]")
            except (ValueError, TypeError):
                continue
            if not isinstance(claims, list):
                continue
            signatures = {}
            for claim in claims:
                if not isinstance(claim, dict) or not claim.get("claim_id"):
                    continue
                key = claim["claim_id"]
                if not isinstance(key, str) or key in signatures:
                    issues["claim_provenance"].append(row["id"])
                    continue
                signatures[key] = tuple(claim.get(field) for field in
                                        ("value", "unit", "operator", "intake", "method"))
            claim_signatures.append(signatures)
        if claim_signatures and any(signatures != claim_signatures[0] for signatures in claim_signatures):
            issues["translation_claims"].append(gid)
        for pattern in (r"[\w.+-]+@[\w.-]+\.\w+", r"\b\d{2}CSE\d{3}\b"):
            if len({tuple(sorted(set(re.findall(pattern, r["answer"], re.I)))) for r in rows}) > 1:
                issues["translation_tokens"].append(gid)
    return dict(issues)
