"""Deterministic corpus quality checks used by the release gate."""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
import json
import re
from urllib.parse import urlsplit

from validate import DATA, normalized

FIELDS = ("intent", "risk_level", "scope_type", "valid_from", "valid_until",
          "review_due", "source_title", "source_locator", "source_checked_at",
          "claim_evidence", "related_groups", "calculation")
SCOPE_TYPES = {"intake", "academic_year", "regulation", "historical", "service", "evergreen"}
RISKS = {"critical", "standard", "informational"}
MARKUP = re.compile(r"<(?:/?(?:div|script|style|p|a|span|iframe|table)\b)[^>]*>", re.I)
NON_CANONICAL_LOCALE_RE = re.compile(r"/(?:lo|eu|pt|en_GB)(?:/|[?#]|$)")
INTERNAL_LEAKAGE_TERMS = ("search-indexed", "công cụ tìm kiếm", "suchmaschinen", "suchindexierten")
VI_DIACRITIC_RE = re.compile(
    r"[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]",
    re.I,
)
DE_MARKER_RE = re.compile(
    r"[äöüß]|\b(?:bitte|klären|prüfen|quelle|gilt|geltend\w*|keine?|jahr\w*|für|mit|der|die|das|"
    r"und|oder|bei|vor|nach|zum|zur|ihren?|jahrgang|regelung\w*|ordnung\w*|bestätig\w*|referenz|"
    r"schätzwert|hinweis\w*|wenden|angaben?|abklären|entsprechend\w*|aktuell\w*|hinweise)\b",
    re.I,
)
ENGLISH_NOTE_RE = re.compile(
    r"\b(?:confirm|confirmed|check with|not confirmed|applicable|independently|verify|"
    r"does not state|applies to|coordinator|please check|note:|check current|this is an estimate)\b",
    re.I,
)
KNOWN_NOTE_ACRONYMS_RE = re.compile(
    r"\b(?:VGU|CSE|IELTS|TestAS|PDF|LCFY|ECTS|IT|GPA|ASA|DAAD|B\.Sc\.|M\.Sc\.|VND|EUR|URL|FAQ|FY|IC)\b"
)
_MONTH_DATE_PATTERNS = (
    (r"\b(?:january|januar)\b", "1"),
    (r"\b(?:february|februar)\b", "2"),
    (r"\b(?:march|märz|maerz)\b", "3"),
    (r"\b(?:april)\b", "4"),
    (r"\b(?:may|mai)\s+(?=\d{1,2}\b|\d{4}\b)|(?<=\d)\s+(?:may|mai)\b", "5"),
    (r"\b(?:june|juni)\b", "6"),
    (r"\b(?:july|juli)\b", "7"),
    (r"\b(?:august)\b", "8"),
    (r"\b(?:september)\b", "9"),
    (r"\b(?:october|oktober)\b", "10"),
    (r"\b(?:november)\b", "11"),
    (r"\b(?:december|dezember)\b", "12"),
)
_PROSE_NUM_PATTERNS = (
    (r"\b(?:two|second|zweiten?|zwei(?:bett)?|double|doppel\w*|hai|đôi|song\s+bằng|thứ\s+hai)\b", "2"),
    (r"\b(?:three|third|dritten?|drei(?:monatig\w*|bett\w*)?|triple|ba|thứ\s+ba)\b", "3"),
    (r"\b(?:four|fourth|vierten?|vier(?:jährig\w*|jahrig\w*)?|bốn|thứ\s+tư)\b", "4"),
    (r"\b(?:five|fifth|fünf\w*|fuenf\w*)\b", "5"),
    (r"\b(?:six|sixth|sechs\w*|sáu)\b", "6"),
    (r"\b(?:seven|seventh|sieben\w*|bảy)\b", "7"),
    (r"\b(?:eight|eighth|acht\w*|tám)\b", "8"),
    (r"\b(?:nine|ninth|neun\w*|chín)\b", "9"),
    (r"\b(?:ten|tenth|zehn\w*|mười)\b", "10"),
)
_NUMERIC_TOKEN_RE = re.compile(
    r"(?<![\d.,])\d{1,3}(?:[., \u00a0]\d{3})+(?!\d|[.,]\d)"
    r"|(?<![\d.,])\d+[.,]\d+(?!\d|[.,]\d)"
    r"|(?<![\d.,])\d+(?!\d|[.,]\d)"
)
_AUDITED_CACHE = None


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


def _audited_source_urls():
    global _AUDITED_CACHE
    path = DATA / "eval" / "reports" / "source_audit.json"
    if not path.exists():
        return frozenset()
    stat = path.stat()
    key = (stat.st_mtime_ns, stat.st_size)
    if _AUDITED_CACHE is None or _AUDITED_CACHE[0] != key:
        data = json.loads(path.read_text(encoding="utf-8"))
        urls = frozenset(
            row["url"] for row in data.get("sources", [])
            if isinstance(row, dict) and isinstance(row.get("url"), str)
            and not NON_CANONICAL_LOCALE_RE.search(row["url"])
        )
        _AUDITED_CACHE = (key, urls)
    return _AUDITED_CACHE[1]


def is_non_localized_note(language, note):
    if language not in {"vi", "de"}:
        return False
    text = (note or "").strip()
    if not text:
        return False
    if ENGLISH_NOTE_RE.search(text):
        return True
    stripped = KNOWN_NOTE_ACRONYMS_RE.sub(" ", text)
    if language == "vi" and not VI_DIACRITIC_RE.search(text):
        return bool(re.search(r"[A-Za-z]{2,}", stripped))
    if language == "de" and not DE_MARKER_RE.search(text):
        return bool(re.search(r"[A-Za-z]{2,}", stripped))
    return False


def _extract_numeric_sets(text):
    s = re.sub(r'https?://[^\s<>"]+', " ", text or "")
    s = re.sub(
        r"\b(20)(\d{2})[–-](\d{2})\b",
        lambda m: f"{m.group(1)}{m.group(2)} {m.group(1)}{m.group(3)}",
        s,
    )
    s = re.sub(r"(?<!năm\s)(?<!học kỳ\s)\b[Tt]hứ\s+(?:[2-7]|Hai|Ba|Tư|Năm|Sáu|Bảy)\b", " ", s)
    s = re.sub(r"\btháng\s+(\d{1,2})\b", r" \1 ", s, flags=re.I)
    for pat, num in _MONTH_DATE_PATTERNS:
        s = re.sub(pat, f" {num} ", s, flags=re.I)

    def parse_matches(txt):
        strict, small = set(), set()
        for m in _NUMERIC_TOKEN_RE.finditer(txt):
            raw = m.group(0)
            if re.fullmatch(r"\d{1,3}(?:[., \u00a0]\d{3})+", raw):
                n = int(re.sub(r"\D", "", raw))
                (strict if n >= 10 else small).add(str(n))
            elif "," in raw or "." in raw:
                d = Decimal(raw.replace(",", "."))
                val = (
                    str(int(d))
                    if d == d.to_integral_value()
                    else format(d.normalize(), "f").rstrip("0").rstrip(".")
                )
                strict.add(val)
            else:
                n = int(raw)
                if n >= 10:
                    strict.add(str(n))
                elif n >= 2:
                    small.add(str(n))
        return strict, small

    _, small_digits = parse_matches(s)
    s_prose = s
    for pat, num in _PROSE_NUM_PATTERNS:
        s_prose = re.sub(pat, f" {num} ", s_prose, flags=re.I)
    strict_all, small_all = parse_matches(s_prose)
    return strict_all, small_digits, small_all


def has_numeric_drift(rows):
    extracted = {r["language"]: _extract_numeric_sets(r.get("answer", "")) for r in rows}
    if len({frozenset(v[0]) for v in extracted.values()}) > 1:
        return True
    langs = list(extracted)
    for a in langs:
        for b in langs:
            if a == b:
                continue
            sa, sb = extracted[a][2], extracted[b][2]
            if (sa - sb) and (sb - sa):
                return True
        for digit in extracted[a][1]:
            if all(digit not in extracted[b][2] for b in langs if b != a):
                return True
    return False


def claim_source_allowed(row, url, audited_urls=None):
    if not isinstance(url, str) or NON_CANONICAL_LOCALE_RE.search(url):
        return False
    if url in (row.get("source"), row.get("secondary_source")):
        return True
    links = {match.rstrip(".,)") for match in re.findall(r'https://[^\s<>"]+', row.get("answer") or "")}
    try:
        parsed = urlsplit(url)
        host = parsed.hostname or ""
    except ValueError:
        return False
    if parsed.scheme != "https" or parsed.username or parsed.password:
        return False
    official = any(host == domain or host.endswith("." + domain)
                   for domain in ("vgu.edu.vn", "frankfurt-university.de"))
    if not official:
        return False
    allowed_audited = set(audited_urls) if audited_urls is not None else _audited_source_urls()
    return url in links or url in allowed_audited


def quality_issues(corpus, groups, today=None):
    today = today or date.today()
    audited_urls = _audited_source_urls()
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
        note_text = row.get("note") or ""
        note_lower = note_text.lower()
        if row.get("verification_status") == "VERIFIED" and "confirm" in note_lower:
            issue("verified_confirm_note")
        if (row.get("status") == "needs_confirmation" or row.get("verification_status") == "CONDITIONAL") and not note_text.strip():
            issue("empty_conditional_note")
        if any(term in note_lower for term in INTERNAL_LEAKAGE_TERMS):
            issue("internal_note_leakage")
        if is_non_localized_note(row.get("language"), note_text):
            issue("non_localized_note")
        if row.get("secondary_source") and row["secondary_source"] == row.get("source"):
            issue("duplicate_secondary_source")
        try:
            dates = {field: parse_date(row.get(field)) for field in
                     ("valid_from", "valid_until", "review_due", "source_checked_at")}
            start, end, due, checked = dates.values()
            if start and end and start > end or checked and checked > today:
                issue("date_order")
            if row.get("scope_type") == "intake":
                if end is not None and end < today:
                    issue("expired_active_intake")
                if (start is not None) != (end is not None) or (
                    row.get("category") == "admission" and end is not None and end >= today and start is None
                ):
                    issue("missing_intake_bounds")
            if not checked or not due or not checked <= due <= checked + timedelta(days=review_interval(row, checked)):
                issue("review_schedule")
            elif due < today:
                issue("overdue")
        except (TypeError, ValueError):
            issue("invalid_date")
        non_canonical_url = any(
            isinstance(val, str) and NON_CANONICAL_LOCALE_RE.search(val)
            for val in (row.get("source"), row.get("secondary_source"), row.get("answer"))
        )
        try:
            related = json.loads(row.get("related_groups") or "[]")
            if not isinstance(related, list) or any(not isinstance(g, str) or g not in groups or g == row["group_id"] for g in related):
                issue("related_groups")
            claims = json.loads(row.get("claim_evidence") or "[]")
            if isinstance(claims, list) and any(
                isinstance(c, dict) and isinstance(c.get("url"), str) and NON_CANONICAL_LOCALE_RE.search(c["url"])
                for c in claims
            ):
                non_canonical_url = True
            if (not isinstance(claims, list) or not claims or not row.get("source_title")
                    or not row.get("source_locator") or not row.get("source_checked_at")
                    or any(not isinstance(c, dict) or not c.get("claim")
                           or not c.get("locator") or not c.get("url")
                           or not claim_source_allowed(row, c["url"], audited_urls)
                           for c in claims)):
                issue("claim_provenance")
            if row.get("calculation") and not calculation_valid(json.loads(row["calculation"])):
                issue("calculation")
        except (TypeError, ValueError):
            issue("metadata_json")
        if non_canonical_url:
            issue("non_canonical_locale_url")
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
        if len({bool(r.get("secondary_source")) for r in rows}) > 1 or len({r.get("secondary_source") or "" for r in rows}) > 1:
            issues["translation_secondary_source"].append(gid)
        if has_numeric_drift([corpus[original["id"]] for original in rows]):
            issues["cross_language_numeric_drift"].append(gid)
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
