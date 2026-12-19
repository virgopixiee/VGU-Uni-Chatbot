"""Deterministic corpus quality checks used by the release gate."""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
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
            # A machine withholding notice has no institutional claim to cite.
            from quarantine import NOTICE
            withheld = (claims == [] and row.get("source_locator") == "Automated quarantine"
                        and row.get("verification_status") == "CONDITIONAL"
                        and row["answer"] == row["question"] + " — " + NOTICE.get(row["language"], ""))
            if (not isinstance(claims, list) or (not claims and not withheld) or not row.get("source_title")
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
    for kind, entries in formatting_contract_issues(corpus, groups).items():
        issues[kind].extend(entries)
    return dict(issues)


_CONTRACT_SENTENCE_ABBR_RE = re.compile(
    r"\b(?:B\.Sc|M\.Sc|Arts?|e\.g|i\.e|etc|No|Dr|Prof|bzw|z\.B|u\.a|d\.h|ca|Abs|Nr|TP\.HCM)\.",
    re.I,
)
_CONTRACT_URL_RE = re.compile(r'https?://[^\s<>"]+', re.I)
_MOJIBAKE_RE = re.compile(
    r"(?:Ã[\x80-\xbf]|Â[\x80-\xbf]|â€[™œž”•–—]|Ä‘|Æ°|á»[\x80-\xbf]|áº[\x80-\xbf]|[\x00-\x08\x0b\x0c\x0e-\x1f])"
)
_STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "is", "it",
    "of", "on", "or", "that", "the", "this", "to", "with",
    "các", "của", "cho", "có", "được", "là", "một", "này", "trong", "tại", "và", "với",
    "als", "am", "an", "auf", "bei", "das", "der", "die", "ein", "eine", "für", "im",
    "in", "ist", "mit", "oder", "sind", "und", "von", "zu", "zum", "zur",
})
_UNIT_OR_PERIOD_RE = re.compile(
    r"(?:VND|VNĐ|đồng|EUR|€|kWh|ECTS|CP|IELTS|TestAS|SAT|ACT|IBD|GED|A4(?:\s*page|\s*-\s*Seite)?|"
    r"trang\s*A4|\d+\s*[–-]\s*\d+\s*k\b|\d+\s*k\b|"
    r"semester|semesters|học\s*kỳ|kỳ|month|months|tháng|Monat(?:e|en)?|"
    r"year|years|năm|Jahr(?:e|en)?|day|days|ngày|Tag(?:e|en)?|"
    r"week|weeks|tuần|Woche(?:n)?|hour|hours|giờ|Stunde(?:n)?|"
    r"card|thẻ|Karte|strap|dây|Band|meal|suất|Mahlzeit|%|percent|phần\s*trăm|Prozent)",
    re.I,
)
_TUITION_MENTION_RE = re.compile(r"\b(?:tuition|học\s*phí|studiengebühr\w*)\b", re.I)
_TUITION_PERIOD_RE = re.compile(
    r"(?:\b(?:semester|semesters|month|months|course|courses|one-time|"
    r"học\s*kỳ|kỳ|tháng|một\s*lần|"
    r"Semester|Monat(?:e|en)?|einmalig)\b|"
    r"(?:per\s+year|a\s+year|/\s*year|\b\d+\s+years?\b|for\s+(?:the\s+|one\s+)?year\b|"
    r"mỗi\s+năm|hàng\s+năm|cả\s+năm|/\s*năm|\b\d+\s+năm\b|"
    r"pro\s+Jahr|\b\d+\s+Jahre\b|für\s+ein\s+Jahr\b)|"
    r"per\s+student|/\s*sinh\s*viên|pro\s+(?:Person|Studierende\w*|Student\w*))",
    re.I,
)
_CRITICAL_YEAR_RE = re.compile(r"\b(2025|2026|2027)\b")
_SCOPE_QUALIFIER_RE = re.compile(
    r"(?:intake|cohort|khóa|năm\s*học|academic\s*year|Jahrgang|Studienjahr|round|đợt|Runde|"
    r"supplement|bổ\s*sung|Nachrück|closing|deadline|hạn|Frist|until|before|from|từ|trước|ab|bis|"
    r"202\d[–-]202\d|decision|quyết\s*định|beschluss|notice|thông\s*báo|mitteilung|annex|phụ\s*lục|anhang|"
    r"regulation|quy\s*chế|ordnung|schedule|biểu\s*phí|tarif|in\s+202\d|năm\s+202\d|für\s+202\d|im\s+Jahr\s+202\d)",
    re.I,
)
_BARE_AFFIRMATIVE_RE = re.compile(r"^(?:Yes\.?|Có\.?|Ja\.?)(?:\s|$)", re.I)
_VI_EXISTENTIAL_CO_RE = re.compile(
    r"^Có\s+(?:lộ\s+trình|thể|chương\s+trình|các|những|một|nhiều|sẵn|cơ\s+hội|khả\s+năng|quy\s+định|lựa\s+chọn)\b"
)
_GUARANTEE_PHRASE_RE = re.compile(
    r"(?:100%\s*guaranteed|guaranteed\s+admission|chắc\s*chắn\s*đậu|chắc\s*chắn\s*trúng\s*tuyển|"
    r"bảo\s*đảm\s*trúng\s*tuyển|garantiert|100%\s*sicher)",
    re.I,
)
_NEGATION_PREFIX_RE = re.compile(
    r"\b(?:not|never|no|cannot|can't|without|not\s+a|không|không\s+thể|chưa|chẳng|"
    r"nicht|kein|keine|keinen|keiner|nie|niemals|ohne)\b",
    re.I,
)
_DIRECT_NEG_OBJ_RE = re.compile(r"^\s+(?:kein\w*|no|none|nothing|never)\b", re.I)


def _split_contract_sentences(text):
    s = _CONTRACT_URL_RE.sub("URL", text or "")
    s = _CONTRACT_SENTENCE_ABBR_RE.sub(lambda m: m.group(0).replace(".", "<DOT>"), s)
    s = re.sub(r"(?<=\d)\.(?=\d)", "<DOT>", s)
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", s) if part.strip()]


def formatting_contract_issues(corpus, groups):
    """Detect formatting, encoding, link, unit/date, bare-guarantee, and serialization defects."""
    issues = defaultdict(list)
    for rid, row in corpus.items():
        answer = row.get("answer") or ""
        question = row.get("question") or ""
        note = row.get("note") or ""
        scope = row.get("applicable_scope") or ""

        # 1. repeated_sentence
        parts = _split_contract_sentences(answer)
        norm_parts = [normalized(p) for p in parts]
        token_sets = [
            [tok for tok in np.split() if tok not in _STOPWORDS]
            for np in norm_parts
        ]
        repeated = False
        for i in range(len(parts)):
            if len(norm_parts[i].split()) < 4:
                continue
            for j in range(i + 1, len(parts)):
                if len(norm_parts[j].split()) < 4:
                    continue
                if norm_parts[i] == norm_parts[j]:
                    repeated = True
                    break
                si, sj = set(token_sets[i]), set(token_sets[j])
                if si and sj and (len(si & sj) / len(si | sj)) >= 0.90:
                    repeated = True
                    break
            if repeated:
                break
        if repeated:
            issues["repeated_sentence"].append(rid)

        # 2. encoding_defect
        if any("\ufffd" in txt or _MOJIBAKE_RE.search(txt) for txt in (question, answer, note, scope)):
            issues["encoding_defect"].append(rid)

        # 3. broken_markdown_or_link
        broken_link = False
        for field_val in (row.get("source"), row.get("secondary_source")):
            if isinstance(field_val, str) and field_val:
                if field_val.startswith("http://") or NON_CANONICAL_LOCALE_RE.search(field_val):
                    broken_link = True
                if re.search(r"[,;:!?]\s*$|\s", field_val):
                    broken_link = True
        if "http://" in answer.lower() or NON_CANONICAL_LOCALE_RE.search(answer):
            broken_link = True
        if answer.count("[") != answer.count("]") or answer.count("(") != answer.count(")"):
            broken_link = True
        if re.search(r"\[[^\]]*\]\(\s*\)|\[[^\]]*\]\([^)\n]*[.,;:!?]\)", answer):
            broken_link = True
        try:
            claims = json.loads(row.get("claim_evidence") or "[]")
        except (ValueError, TypeError):
            claims = []
        if isinstance(claims, list):
            for c in claims:
                if isinstance(c, dict) and isinstance(c.get("url"), str) and c["url"]:
                    cu = c["url"]
                    if cu.startswith("http://") or NON_CANONICAL_LOCALE_RE.search(cu) or re.search(r"[,;:!?]\s*$|\s", cu):
                        broken_link = True
        if broken_link:
            issues["broken_markdown_or_link"].append(rid)

        # 4. unqualified_date_or_unit
        has_fee_claim = isinstance(claims, list) and any(
            isinstance(c, dict) and isinstance(c.get("value"), (int, float))
            and isinstance(c.get("unit"), str)
            and any(tok in c["unit"].upper() for tok in ("VND", "EUR", "ĐỒNG"))
            for c in claims
        )
        unqualified = False
        stripped_ans = _CONTRACT_URL_RE.sub(" ", answer)
        has_large_amount = bool(
            re.search(
                r"(?<![\d.])\d{1,3}(?:[.,]\d{3})+(?!\d)|\b\d+\s*(?:VND|VNĐ|EUR|đồng)\b|(?:VND|VNĐ|EUR)\s*\d+",
                stripped_ans,
                re.I,
            )
        )
        if row.get("scope_type") in {"intake", "historical", "academic_year"} or has_fee_claim:
            if (has_fee_claim or (row.get("category") in {"tuition", "scholarship"} and has_large_amount)) and not _UNIT_OR_PERIOD_RE.search(stripped_ans):
                unqualified = True
        if (row.get("category") == "tuition" or row.get("scope_type") == "intake") and _TUITION_MENTION_RE.search(stripped_ans):
            if (has_fee_claim or has_large_amount) and not _TUITION_PERIOD_RE.search(stripped_ans):
                unqualified = True
        if row.get("risk_level") == "critical" and _CRITICAL_YEAR_RE.search(answer):
            if not scope.strip() and not _SCOPE_QUALIFIER_RE.search(answer):
                unqualified = True
        if unqualified:
            issues["unqualified_date_or_unit"].append(rid)

        # 5. unsupported_guarantee
        guarantee_hit = False
        stripped_start = answer.strip()
        if (
            row.get("verification_status") == "CONDITIONAL"
            and _BARE_AFFIRMATIVE_RE.match(stripped_start)
            and not _VI_EXISTENTIAL_CO_RE.match(stripped_start)
        ):
            guarantee_hit = True
        if not guarantee_hit:
            for sent in parts:
                m = _GUARANTEE_PHRASE_RE.search(sent)
                if m:
                    clause_prefix = re.split(r"[,;:]", sent[:m.start()])[-1]
                    if not _NEGATION_PREFIX_RE.search(clause_prefix) and not _DIRECT_NEG_OBJ_RE.match(sent[m.end():]):
                        guarantee_hit = True
                        break
        if guarantee_hit:
            issues["unsupported_guarantee"].append(rid)

        # 6. serialized_page_loss (serving languages en, vi)
        if row.get("language") in {"en", "vi"}:
            lines = [question.strip(), answer.strip(), f"Topic: {(row.get('category') or '').replace('_', ' ')}"]
            year_val = row.get("year")
            if year_val:
                year_str = str(int(year_val)) if isinstance(year_val, float) and year_val.is_integer() else str(year_val).strip()
                lines.append(f"Applies to: {year_str}")
            else:
                year_str = ""
            status_val = (row.get("status") or "").lower()
            if status_val == "needs_confirmation" or "confirm" in note.lower():
                lines.append(f"Note: {note.strip() or 'Not confirmed. Check with VGU.'}")
            page_text = "\n".join(lines)
            if not question.strip() or not answer.strip():
                issues["serialized_page_loss"].append(rid)
            elif year_str and year_str not in page_text:
                issues["serialized_page_loss"].append(rid)
            elif row.get("verification_status") == "CONDITIONAL":
                if status_val != "needs_confirmation" or not note.strip() or note.strip() not in page_text:
                    issues["serialized_page_loss"].append(rid)

    return dict(issues)


_CLAIM_STATE_REQUIRED_FIELDS = {
    "claim_key", "dependent_group_ids", "base_claim_key", "language", "languages_present",
    "subject", "value", "unit", "operator", "intake_or_term", "method", "round",
    "effective_period", "exception", "evidence_type", "url", "section",
    "supporting_text_fingerprint", "observed_date", "next_check", "resolution",
    "derived_claims", "blocking_reasons",
}
_VALID_RESOLUTIONS = {"supported", "known_uncertainty", "unavailable"}


def validate_claim_state(corpus, claim_state_path):
    """Validate that claim_state.jsonl maps 1:1 to structured workbook claims and invariants."""
    path = Path(claim_state_path)
    if not path.exists():
        return {"claim_state_mismatch": [f"missing:{path}"]}

    expected_groups = defaultdict(set)
    expected_langs = defaultdict(set)
    for row in corpus.values():
        try:
            claims = json.loads(row.get("claim_evidence") or "[]")
        except (ValueError, TypeError):
            continue
        if not isinstance(claims, list):
            continue
        for claim in claims:
            if isinstance(claim, dict) and isinstance(claim.get("claim_id"), str) and claim["claim_id"]:
                cid = claim["claim_id"]
                expected_groups[cid].add(row["group_id"])
                expected_langs[cid].add(row["language"])

    records = []
    mismatches = []
    try:
        raw_lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        for idx, line in enumerate(raw_lines, start=1):
            rec = json.loads(line)
            if not isinstance(rec, dict):
                mismatches.append(f"line_{idx}_not_object")
                continue
            records.append(rec)
    except (OSError, ValueError) as exc:
        return {"claim_state_mismatch": [f"parse_error:{exc}"]}

    keys = [rec.get("claim_key") for rec in records]
    if any(not isinstance(k, str) or not k for k in keys):
        mismatches.append("missing_claim_key")
    if len(set(keys)) != len(keys):
        mismatches.append("duplicate_claim_keys")
    if keys != sorted(k for k in keys if isinstance(k, str)):
        mismatches.append("unsorted_claim_keys")

    by_key = {rec["claim_key"]: rec for rec in records if isinstance(rec.get("claim_key"), str)}
    missing_from_file = sorted(set(expected_groups) - set(by_key))
    extra_in_file = sorted(set(by_key) - set(expected_groups))
    if missing_from_file:
        mismatches.extend(f"missing_claim:{k}" for k in missing_from_file)
    if extra_in_file:
        mismatches.extend(f"extra_claim:{k}" for k in extra_in_file)

    for key, rec in sorted(by_key.items()):
        if not (_CLAIM_STATE_REQUIRED_FIELDS <= set(rec)):
            mismatches.append(f"missing_fields:{key}")
            continue
        res = rec.get("resolution")
        reasons = rec.get("blocking_reasons")
        if res not in _VALID_RESOLUTIONS or not isinstance(reasons, list):
            mismatches.append(f"invalid_resolution:{key}")
            continue
        if res == "unavailable" and not reasons:
            mismatches.append(f"unavailable_without_blocking_reasons:{key}")
        if res == "supported" and reasons:
            mismatches.append(f"supported_with_blocking_reasons:{key}")
        if key in expected_groups:
            if sorted(rec.get("dependent_group_ids") or []) != sorted(expected_groups[key]):
                mismatches.append(f"dependent_groups_mismatch:{key}")
            if sorted(rec.get("languages_present") or []) != sorted(expected_langs[key]):
                mismatches.append(f"languages_mismatch:{key}")
        base_key = rec.get("base_claim_key")
        if base_key is not None:
            base_rec = by_key.get(base_key)
            if base_rec is None:
                mismatches.append(f"missing_base_claim:{key}:{base_key}")
            elif base_rec.get("resolution") in {"unavailable", "known_uncertainty"}:
                if res != "unavailable" or f"base_claim_blocked:{base_key}" not in reasons:
                    mismatches.append(f"unblocked_derived_claim:{key}:{base_key}")
        for derived in rec.get("derived_claims") or []:
            dkey = derived.get("claim_key") if isinstance(derived, dict) else None
            drec = by_key.get(dkey) if dkey else None
            if not drec or drec.get("base_claim_key") != key:
                mismatches.append(f"derived_claim_mismatch:{key}:{dkey}")

    return {"claim_state_mismatch": mismatches} if mismatches else {}
