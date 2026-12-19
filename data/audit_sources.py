"""Inspect official source availability. Content matches require human review."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import json
import subprocess
import shutil
from collections import defaultdict
from pathlib import Path
from time import sleep
from urllib.parse import urlsplit

import httpx

from validate import DATA, WORKBOOK, binary_sha256, canonical_text_sha256, normalized, read_corpus, write_text_lf
from quality import calculation_valid, claim_source_allowed, contains_decimal, contains_integer, parse_date, scoped_claim_issues
import re


class Document(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text = []
        self.hidden = None

    def handle_starttag(self, tag, attrs):
        if self.hidden is None and tag in {"script", "style"}:
            self.hidden = tag

    def handle_endtag(self, tag):
        if tag == self.hidden:
            self.hidden = None

    def handle_data(self, data):
        if self.hidden is None:
            self.text.append(data)


def official(url):
    host = urlsplit(url).hostname or ""
    return urlsplit(url).scheme == "https" and (
        host == "vgu.edu.vn" or host.endswith(".vgu.edu.vn")
        or host == "frankfurt-university.de" or host.endswith(".frankfurt-university.de")
    )


def classify(body, content_type, status, destination, expected=()):
    if status in {404, 410}:
        return "missing", None
    if status != 200:
        return "unavailable", None
    if not official(destination):
        return "unexpected_destination", None
    if body.startswith(b"%PDF-"):
        tool = shutil.which("pdftotext")
        if expected and tool:
            try:
                result = subprocess.run([tool, "-layout", "-", "-"], input=body,
                                        capture_output=True, timeout=12, check=True)
                return fingerprint(result.stdout.decode("utf-8", "replace"), expected)
            except (OSError, subprocess.SubprocessError):
                pass
        if expected:
            try:
                from pypdf import PdfReader
                from pypdf.errors import PyPdfError
            except ImportError:
                return "manual_pdf", sha256(body).hexdigest()
            try:
                pages = PdfReader(BytesIO(body)).pages
                text = "\n".join((page.extract_text() or "") for page in pages)
                if normalized(text):
                    return fingerprint(text, expected)
            except (PyPdfError, OSError, ValueError, RuntimeError):
                pass
        return "manual_pdf", sha256(body).hexdigest()
    if "html" not in content_type:
        return "manual_format", None
    doc = Document()
    doc.feed(body.decode("utf-8", "replace"))
    visible = " ".join(doc.text)
    if len(normalized(visible)) < 300 or "{txtnoidung|decodeHtml}" in visible:
        return "manual_render", sha256(normalized(visible).encode()).hexdigest()
    return fingerprint(visible, expected)


def fingerprint(content, anchors):
    content = normalized(content)
    passages = []
    for anchor in anchors:
        needle = normalized(anchor)
        if not needle:
            continue
        position = content.find(needle)
        if position == -1:
            return "locator_unmatched", sha256(content.encode()).hexdigest()
        passages.append(content[max(0, position - 100):position + len(needle) + 100])
    return "accessible", sha256(("\n".join(passages) if passages else content).encode()).hexdigest()


def fetch(url, client, expected=()):
    current = url
    for _ in range(8):
        if not official(current):
            return {"url": url, "destination": current, "state": "unexpected_destination"}
        with client.stream("GET", current) as response:
            if response.is_redirect and "location" in response.headers:
                current = str(response.url.join(response.headers["location"]))
                continue
            body = bytearray()
            for chunk in response.iter_bytes():
                body.extend(chunk)
                if len(body) > 12_000_000:
                    return {"url": url, "destination": current, "state": "manual_size"}
            state, digest = classify(bytes(body), response.headers.get("content-type", ""),
                                     response.status_code, current, expected)
            if (urlsplit(url).path.strip("/") and not urlsplit(current).path.strip("/")
                    and state == "accessible"):
                state = "unexpected_destination"
            return {"url": url, "state": state, "destination": current,
                    "http_status": response.status_code, "sha256": digest}
    return {"url": url, "state": "redirect_limit"}


def inspect(url, client, expected=()):
    for attempt in range(2):
        try:
            result = fetch(url, client, expected)
            if result.get("http_status") not in {429, 500, 502, 503, 504}:
                return result
        except httpx.HTTPError as error:
            result = {"url": url, "state": "unavailable", "error": type(error).__name__}
        if attempt == 0:
            sleep(1)
    return result


_BAD_SOURCE_STATES = {"missing", "unavailable", "unexpected_destination", "redirect_limit", "locator_unmatched"}


def _effective_period(row: dict) -> str | None:
    vf = (row.get("valid_from") or "").strip()
    vu = (row.get("valid_until") or "").strip()
    scope = (row.get("applicable_scope") or "").strip()
    if vf and vu:
        return f"{vf}/{vu}" + (f" ({scope})" if scope else "")
    return scope or None


def _is_accessible_anchored(sr: dict | None, anchor: str | None = None) -> bool:
    if not sr or sr.get("state") != "accessible" or sr.get("http_status") != 200 or sr.get("changed"):
        return False
    anchors = sr.get("checked_anchors") or []
    if not anchors:
        return False
    if anchor:
        target = normalized(anchor)
        return any(target in normalized(a) or normalized(a) in target for a in anchors)
    return True


_ALT_NUM_RE = re.compile(
    r"(?<![\d.,])(?:\d{1,3}(?:[., \u00a0]\d{3})+|\d+[.,]\d+|\d+)(?!\d|[.,]\d)"
)
_ALT_GENERIC_UNIT_TOKENS = frozenset({
    "point", "points", "score", "scores", "scale", "of", "per", "in", "the", "or", "and",
    "a", "an", "to", "for", "from", "on", "at", "by", "level",
})
_ALT_UNIT_SYNONYMS = {
    "year": ("year", "years", "yr", "yrs", "năm", "jahr", "jahre", "jahren"),
    "years": ("year", "years", "yr", "yrs", "năm", "jahr", "jahre", "jahren"),
    "month": ("month", "months", "tháng", "monat", "monate", "monaten"),
    "months": ("month", "months", "tháng", "monat", "monate", "monaten"),
    "week": ("week", "weeks", "tuần", "woche", "wochen"),
    "weeks": ("week", "weeks", "tuần", "woche", "wochen"),
    "day": ("day", "days", "ngày", "tag", "tage", "tagen"),
    "days": ("day", "days", "ngày", "tag", "tage", "tagen"),
    "semester": ("semester", "semesters", "học kỳ", "kỳ"),
    "semesters": ("semester", "semesters", "học kỳ", "kỳ"),
    "vnd": ("vnd", "vnđ", "đồng"),
    "eur": ("eur", "euro", "€"),
    "person": ("person", "student", "students", "sinh viên", "studierende"),
    "student": ("person", "student", "students", "sinh viên", "studierende"),
}


def _anchor_has_unit_or_subject_context(anchor: str, claim: dict) -> bool:
    norm_a = normalized(anchor)
    a_tokens = set(norm_a.split())
    unit = claim.get("unit")
    if isinstance(unit, str) and unit.strip():
        if "%" in unit and ("%" in anchor or "percent" in norm_a or "phan tram" in norm_a or "prozent" in norm_a):
            return True
        if "€" in unit and ("€" in anchor or "eur" in a_tokens or "euro" in a_tokens):
            return True
        raw_unit_tokens = [
            tok for tok in normalized(unit).split()
            if tok not in _ALT_GENERIC_UNIT_TOKENS and (len(tok) >= 2 or tok.isalpha())
        ]
        for utok in raw_unit_tokens:
            synonyms = _ALT_UNIT_SYNONYMS.get(utok, (utok,))
            if any(syn in a_tokens or (len(syn.split()) > 1 and normalized(syn) in norm_a) for syn in synonyms):
                return True
        return False

    # No unit on claim: require a meaningful subject token from claim / answer_anchor / claim_id
    subject_src = " ".join(
        str(claim.get(k) or "")
        for k in ("claim", "answer_anchor", "claim_id")
    )
    subj_tokens = [
        tok for tok in normalized(subject_src).split()
        if len(tok) >= 4 and not tok.isdigit() and tok not in _ALT_GENERIC_UNIT_TOKENS
    ]
    return any(tok in a_tokens for tok in subj_tokens)


def _alt_source_establishes_claim(sr: dict | None, occ_claims: list[dict], row: dict) -> bool:
    if not _is_accessible_anchored(sr):
        return False
    anchors = sr.get("checked_anchors") or []
    anchors_joined = " | ".join(anchors)
    for c in occ_claims:
        src_anchor = c.get("source_anchor")
        if isinstance(src_anchor, str) and normalized(src_anchor):
            if any(normalized(src_anchor) in normalized(a) for a in anchors):
                return True
        ans_anchor = c.get("answer_anchor")
        if isinstance(ans_anchor, str) and len(normalized(ans_anchor)) >= 12:
            if any(normalized(ans_anchor) in normalized(a) for a in anchors):
                return True
        val = c.get("value")
        if val is None:
            continue
        # For multi-value or range answer_anchors, never accept a bare/partial match
        if isinstance(ans_anchor, str) and ans_anchor.strip():
            ans_nums = set(_ALT_NUM_RE.findall(ans_anchor))
            if len(ans_nums) > 1:
                all_present = True
                for raw_num in ans_nums:
                    if "," in raw_num or "." in raw_num:
                        if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", raw_num):
                            if not contains_integer(anchors_joined, int(re.sub(r"\D", "", raw_num))):
                                all_present = False
                                break
                        else:
                            if not contains_decimal(anchors_joined, float(raw_num.replace(",", "."))):
                                all_present = False
                                break
                    else:
                        if not contains_integer(anchors_joined, int(raw_num)):
                            all_present = False
                            break
                if not all_present:
                    continue

        if type(val) is int:
            if any(contains_integer(a, val) and _anchor_has_unit_or_subject_context(a, c) for a in anchors):
                return True
        elif type(val) is float:
            if any(contains_decimal(a, val) and _anchor_has_unit_or_subject_context(a, c) for a in anchors):
                return True
        elif isinstance(val, str) and val.strip():
            norm_v = normalized(val)
            if len(norm_v) >= 8 and any(norm_v in normalized(a) for a in anchors):
                return True
            if any(norm_v in normalized(a) and _anchor_has_unit_or_subject_context(a, c) for a in anchors):
                return True
    return False


def evaluate_claim_state(
    corpus: dict,
    groups: dict,
    source_report: dict,
    manual_records: dict,
    today: date | None = None,
    workbook_sha256: str | None = None,
    passage_checks: dict | None = None,
) -> list[dict]:
    """Evaluate claim-level evidence state deterministically from workbook, audit, and manual checks."""
    today = today or date.today()
    if workbook_sha256 is None:
        workbook_sha256 = binary_sha256(WORKBOOK) if WORKBOOK.exists() else source_report.get("workbook_sha256")

    source_rows = {
        row["url"]: row
        for row in source_report.get("sources", [])
        if isinstance(row, dict) and row.get("url")
    }
    manual_by_url = {
        rec["url"]: rec
        for rec in manual_records.get("reviews", [])
        if isinstance(rec, dict) and rec.get("url")
    }
    observed_date = source_report.get("checked_at")

    # Identify derived claims from valid calculations
    derived_by_base: dict[str, list[dict]] = defaultdict(list)
    base_claim_by_key: dict[str, str] = {}
    calc_invalid_groups: set[str] = set()
    for gid, rows in sorted(groups.items()):
        for row in rows:
            raw_calc = row.get("calculation")
            if not raw_calc:
                continue
            try:
                calc = json.loads(raw_calc)
            except (ValueError, TypeError):
                calc_invalid_groups.add(gid)
                continue
            if not calculation_valid(calc):
                calc_invalid_groups.add(gid)
                continue
            operand_claim = calc.get("operand_claim")
            if not operand_claim:
                continue
            if row["language"] != "en":
                continue
            try:
                claims = json.loads(row.get("claim_evidence") or "[]")
            except (ValueError, TypeError):
                continue
            for c in claims:
                cid = c.get("claim_id")
                if not cid or cid == operand_claim:
                    continue
                val = c.get("value")
                if val is not None and Decimal(str(val)) == Decimal(str(calc["result"])):
                    derived_by_base[operand_claim].append({
                        "claim_key": cid,
                        "group_id": gid,
                        "operation": calc["operation"],
                        "multiplier": calc["operands"][1],
                        "derived_value": calc["result"],
                        "unit": calc["unit"],
                    })
                    base_claim_by_key[cid] = operand_claim
                elif cid.endswith("_inputs"):
                    base_claim_by_key[cid] = operand_claim

    # Check workbook claim/calculation integrity
    scoped_issues = scoped_claim_issues(corpus)
    bad_claim_rows = set(scoped_issues.get("claim_answer_mismatch", [])) | set(scoped_issues.get("claim_numeric_mismatch", []))
    bad_calc_rows = set(scoped_issues.get("calculation_answer_mismatch", [])) | set(scoped_issues.get("calculation_operand_mismatch", []))
    conflicting_claim_ids = set(scoped_issues.get("conflicting_claims", []))

    # Collect all structured claim occurrences
    occurrences: dict[str, list[tuple[dict, dict]]] = defaultdict(list)
    for row in corpus.values():
        try:
            claims = json.loads(row.get("claim_evidence") or "[]")
        except (ValueError, TypeError):
            continue
        if not isinstance(claims, list):
            continue
        for c in claims:
            if isinstance(c, dict) and isinstance(c.get("claim_id"), str) and c["claim_id"]:
                occurrences[c["claim_id"]].append((row, c))

    records: list[dict] = []
    for claim_key in sorted(occurrences):
        occ = occurrences[claim_key]
        dep_groups = sorted({row["group_id"] for row, _ in occ})
        langs_present = sorted({row["language"] for row, _ in occ})
        lang_field = "all" if langs_present == ["de", "en", "vi"] or len(langs_present) > 1 else langs_present[0]

        # Prefer primary non-derived EN occurrence for canonical display metadata
        non_calc_groups = [g for g in dep_groups if not any(r.get("calculation") for r in groups[g])]
        primary_gid = non_calc_groups[0] if non_calc_groups else dep_groups[0]
        primary_occ = next(
            ((r, c) for r, c in occ if r["group_id"] == primary_gid and r["language"] == "en"),
            next(((r, c) for r, c in occ if r["language"] == "en"), occ[0]),
        )
        primary_row, primary_claim = primary_occ

        # Collect due dates
        due_dates = [
            str(r["review_due"])
            for gid in dep_groups
            for r in groups[gid]
            if r.get("review_due")
        ]
        next_check = min(due_dates) if due_dates else None

        intake_val = primary_claim.get("intake")
        if intake_val is not None:
            intake_or_term = str(intake_val)
        elif primary_row.get("year"):
            y = primary_row["year"]
            intake_or_term = str(int(y)) if isinstance(y, float) and y.is_integer() else str(y)
        else:
            intake_or_term = None

        # Determine source status (alternative exact accessible anchored URLs first)
        cited_urls = []
        for r, c in sorted(occ, key=lambda item: (item[0]["group_id"] != primary_gid, item[0]["language"] != "en", item[0]["id"])):
            u = c.get("url")
            if u and u not in [x[0] for x in cited_urls]:
                cited_urls.append((u, c.get("source_anchor"), c.get("locator")))

        selected_url = cited_urls[0][0] if cited_urls else primary_row.get("source")
        selected_section = cited_urls[0][2] if cited_urls and cited_urls[0][2] else primary_row.get("source_locator")
        selected_sr = source_rows.get(selected_url)
        evidence_type = (selected_sr or {}).get("state") or "unknown"
        fingerprint = (selected_sr or {}).get("sha256")
        blocking_reasons: list[str] = []

        # 1. Check if any cited URL itself is accessible & anchored
        acc_cited = next(
            ((u, loc) for u, anchor, loc in cited_urls if _is_accessible_anchored(source_rows.get(u), anchor)),
            None,
        )
        if passage_checks is not None:
            # The maintenance projection supplies per-claim observations, never
            # URL-level approvals. Keep all date, calculation and cascade checks.
            match = passage_checks.get(claim_key)
            if not match or not match.get("passage") or match.get("reason"):
                blocking_reasons.append("no_verified_passage")
            else:
                selected_url = match["url"]
                selected_section = next((loc for u, _, loc in cited_urls if u == selected_url),
                                        "Verified alternate programme table")
                fingerprint = match["passage"]
                evidence_type = "automated_passage_check"
        elif acc_cited is not None:
            selected_url, acc_loc = acc_cited
            if acc_loc:
                selected_section = acc_loc
            selected_sr = source_rows.get(selected_url)
            evidence_type = "accessible"
            fingerprint = (selected_sr or {}).get("sha256")
        else:
            # 2. Check alternative exact accessible anchored URLs on dependent groups
            occ_claims = [c for _, c in occ]
            alt_acc_url = None
            for gid in dep_groups:
                en_row = next((r for r in groups[gid] if r["language"] == "en"), groups[gid][0])
                for cand in (en_row.get("source"), en_row.get("secondary_source")):
                    if cand and cand != selected_url and _alt_source_establishes_claim(source_rows.get(cand), occ_claims, en_row):
                        alt_acc_url = cand
                        break
                if alt_acc_url:
                    break

            if alt_acc_url is not None:
                selected_url = alt_acc_url
                selected_sr = source_rows.get(alt_acc_url)
                evidence_type = "accessible"
                fingerprint = (selected_sr or {}).get("sha256")
            else:
                # 3. Validate cited URL(s) + manual_source_checks.json
                u = selected_url
                sr = source_rows.get(u)
                if sr is None:
                    blocking_reasons.append("source_missing_from_audit")
                elif sr.get("changed"):
                    blocking_reasons.append("source_changed")
                elif sr.get("state") in _BAD_SOURCE_STATES:
                    blocking_reasons.append(f"source_{sr['state']}")
                elif sr.get("http_status") != 200:
                    blocking_reasons.append(f"source_http_{sr.get('http_status')}")
                elif sr.get("state") in {"manual_pdf", "manual_render"}:
                    rec = manual_by_url.get(u)
                    is_critical = any(
                        groups[gid][0].get("risk_level") == "critical"
                        for gid in dep_groups if gid in groups
                    )
                    covered_groups = {
                        ch.get("group_id")
                        for ch in (rec or {}).get("checks", [])
                        if isinstance(ch, dict) and ch.get("locator") and ch.get("finding")
                    }
                    claim_uses_rec = bool(rec and (is_critical or (set(dep_groups) & covered_groups)))
                    if claim_uses_rec:
                        if manual_records.get("workbook_sha256") != workbook_sha256:
                            blocking_reasons.append("manual_check_workbook_hash_mismatch")
                        if rec.get("audit_sha256") != sr.get("sha256"):
                            blocking_reasons.append("manual_check_audit_hash_mismatch")
                        try:
                            verified_on = parse_date(rec.get("verified_on"))
                            expires_on = parse_date(rec.get("expires_on"))
                        except (TypeError, ValueError):
                            verified_on, expires_on = None, None
                        if not verified_on or not expires_on:
                            blocking_reasons.append("manual_check_invalid_dates")
                        else:
                            if today > expires_on:
                                blocking_reasons.append(f"manual_check_expired:{expires_on.isoformat()}")
                            elif today < verified_on:
                                blocking_reasons.append(f"manual_check_not_yet_valid:{verified_on.isoformat()}")
                            if expires_on > verified_on + timedelta(days=30):
                                blocking_reasons.append("manual_check_window_exceeded")
                        critical_dep = {
                            gid for gid in dep_groups
                            if gid in groups and groups[gid][0].get("risk_level") == "critical"
                        }
                        if critical_dep and not (critical_dep <= covered_groups):
                            blocking_reasons.append("manual_check_group_not_covered")
                    elif is_critical:
                        blocking_reasons.append("manual_check_missing")
                    else:
                        # Non-critical manual_render/manual_pdf without group entry in manual_source_checks.json:
                        # require workbook review_evidence on every dependent row.
                        if not all((r.get("review_evidence") or "").strip() for gid in dep_groups for r in groups[gid]):
                            blocking_reasons.append("missing_review_evidence")
                else:
                    blocking_reasons.append(f"source_{sr.get('state') or 'unknown'}")

        if next_check:
            try:
                if parse_date(next_check) < today:
                    blocking_reasons.append(f"review_due_expired:{next_check}")
            except (TypeError, ValueError):
                blocking_reasons.append("invalid_review_due")

        if claim_key in conflicting_claim_ids:
            blocking_reasons.append("conflicting_claims")
        if any(r["id"] in bad_claim_rows for r, _ in occ):
            blocking_reasons.append("claim_anchor_mismatch")
        if any(gid in calc_invalid_groups or any(r["id"] in bad_calc_rows for r in groups[gid]) for gid in dep_groups):
            blocking_reasons.append("calculation_invalid")

        is_known_uncertainty = primary_row.get("verification_status") == "CONDITIONAL"
        if blocking_reasons:
            resolution = "unavailable"
        elif is_known_uncertainty:
            resolution = "known_uncertainty"
        else:
            resolution = "supported"

        derived_list = sorted(derived_by_base.get(claim_key, []), key=lambda d: (d["group_id"], d["claim_key"]))
        records.append({
            "claim_key": claim_key,
            "dependent_group_ids": dep_groups,
            "base_claim_key": base_claim_by_key.get(claim_key),
            "language": lang_field,
            "languages_present": langs_present,
            "subject": primary_row.get("category"),
            "value": primary_claim.get("value"),
            "unit": primary_claim.get("unit"),
            "operator": primary_claim.get("operator"),
            "intake_or_term": intake_or_term,
            "method": primary_claim.get("method"),
            "round": primary_claim.get("round"),
            "effective_period": _effective_period(primary_row),
            "exception": primary_row.get("note") or None,
            "evidence_type": evidence_type,
            "url": selected_url,
            "section": selected_section,
            "supporting_text_fingerprint": fingerprint,
            "observed_date": observed_date,
            "next_check": next_check,
            "resolution": resolution,
            "derived_claims": derived_list,
            "blocking_reasons": list(dict.fromkeys(blocking_reasons)),
        })

    # Cascade blocks from base claims to derived claims until fixed point
    by_key = {rec["claim_key"]: rec for rec in records}
    changed = True
    while changed:
        changed = False
        for rec in records:
            base_key = rec.get("base_claim_key")
            if not base_key:
                continue
            base_rec = by_key.get(base_key)
            if base_rec is None or base_rec["resolution"] in {"unavailable", "known_uncertainty"}:
                reason = f"base_claim_blocked:{base_key}"
                if rec["resolution"] != "unavailable" or reason not in rec["blocking_reasons"]:
                    rec["resolution"] = "unavailable"
                    if reason not in rec["blocking_reasons"]:
                        rec["blocking_reasons"].append(reason)
                    changed = True

    return records


def write_claim_state(records: list[dict], output_path: Path) -> None:
    """Write claim_state.jsonl sorted by claim_key with UTF-8 LF line endings."""
    ordered = sorted(records, key=lambda rec: rec["claim_key"])
    body = "".join(json.dumps(rec, ensure_ascii=False) + "\n" for rec in ordered)
    write_text_lf(output_path, body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--previous", type=Path, help="Compare with a previous audit report")
    parser.add_argument(
        "--claim-state",
        nargs="?",
        const=DATA / "eval" / "claim_state.jsonl",
        type=Path,
        help="Write claim_state.jsonl (defaults to data/eval/claim_state.jsonl)",
    )
    parser.add_argument(
        "--update-claim-state",
        action="store_true",
        help="Write data/eval/claim_state.jsonl from the active or specified source audit",
    )
    parser.add_argument(
        "--source-audit",
        type=Path,
        default=DATA / "eval" / "reports" / "source_audit.json",
        help="Source audit JSON to use when generating claim_state without running a live fetch",
    )
    parser.add_argument("--today", type=str, help="Override evaluation date (YYYY-MM-DD)")
    args = parser.parse_args()
    eval_today = parse_date(args.today) if args.today else date.today()
    corpus, groups = read_corpus()

    report_obj = None
    if args.output or (args.claim_state is None and not args.update_claim_state):
        groups_by_url, anchors_by_url = defaultdict(set), defaultdict(set)
        for row in corpus.values():
            for field in ("source", "secondary_source"):
                if row.get(field):
                    groups_by_url[row[field]].add(row["group_id"])
            for claim in json.loads(row.get("claim_evidence") or "[]"):
                url = claim.get("url")
                if url and claim_source_allowed(row, url):
                    groups_by_url[url].add(row["group_id"])
                    if claim.get("source_anchor"):
                        anchors_by_url[url].add(claim["source_anchor"])
        source_anchors_path = DATA / "eval" / "source_anchors.json"
        if source_anchors_path.exists():
            for url, anchors in json.loads(source_anchors_path.read_text(encoding="utf-8")).items():
                if url not in groups_by_url or not isinstance(anchors, list) or any(
                        not isinstance(anchor, str) or not normalized(anchor) for anchor in anchors):
                    raise ValueError(f"Invalid source anchors for {url}")
                anchors_by_url[url].update(anchors)
        urls = sorted(groups_by_url)

        previous = {}
        if args.previous:
            previous = {item["url"]: item for item in
                        json.loads(args.previous.read_text(encoding="utf-8"))["sources"] if item.get("sha256")}
        with httpx.Client(timeout=12, headers={"User-Agent": "Mozilla/5.0"}) as client:
            with ThreadPoolExecutor(max_workers=6) as pool:
                results = list(pool.map(lambda url: inspect(url, client, sorted(anchors_by_url[url])), urls))
        for item in results:
            item["groups"] = sorted(groups_by_url[item["url"]])
            item["checked_anchors"] = sorted(anchors_by_url[item["url"]])
            prior = previous.get(item["url"])
            if prior and item.get("sha256"):
                if prior.get("checked_anchors", []) == item["checked_anchors"]:
                    item["changed"] = prior["sha256"] != item["sha256"]
                else:
                    item["anchor_set_changed"] = True
        anchor_hash = binary_sha256(source_anchors_path) if source_anchors_path.exists() else None
        anchor_canonical_hash = canonical_text_sha256(source_anchors_path) if source_anchors_path.exists() else None
        report_obj = {
            "checked_at": eval_today.isoformat(),
            "workbook_sha256": binary_sha256(WORKBOOK),
            "source_anchors_sha256": anchor_hash,
            "source_anchors_canonical_sha256": anchor_canonical_hash,
            "canonical_source_anchors_sha256": anchor_canonical_hash,
            "sources": results,
        }
        report = json.dumps(report_obj, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            write_text_lf(args.output, report)
        else:
            print(report, end="")

    claim_state_target = args.claim_state or (DATA / "eval" / "claim_state.jsonl" if args.update_claim_state else None)
    if claim_state_target is not None:
        if report_obj is None:
            report_obj = json.loads(args.source_audit.read_text(encoding="utf-8"))
        manual_path = DATA / "eval" / "reports" / "manual_source_checks.json"
        manual_records = json.loads(manual_path.read_text(encoding="utf-8")) if manual_path.exists() else {}
        claim_records = evaluate_claim_state(corpus, groups, report_obj, manual_records, today=eval_today)
        write_claim_state(claim_records, claim_state_target)
        print(f"Wrote {len(claim_records)} claim_state records to {claim_state_target}")


if __name__ == "__main__":
    main()
