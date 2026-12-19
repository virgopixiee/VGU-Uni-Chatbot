"""Pure decisions and deterministic workbook projection for maintenance."""

import json
import re
from collections import defaultdict
from datetime import date, timedelta

from evidence import SPECIAL, digest, tuition
from quality import calculation_valid, contains_anchor, review_interval
from validate import DATA

ROOT = DATA / "maintenance"
MASTER = ROOT / "master" / "source.xlsx"
FEES = ("cse_domestic_2026", "cse_international_2026")
AMOUNTS = (43700000, 65550000)
NOTICE = {
    "en": "This detail cannot currently be verified. Check the official VGU notice for your intake before relying on it.",
    "vi": "Hiện chưa thể xác minh thông tin này. Vui lòng xem thông báo chính thức của VGU áp dụng cho khóa của bạn.",
    "de": "Diese Angabe ist derzeit nicht bestätigt. Bitte prüfen Sie die offizielle VGU-Mitteilung für Ihren Jahrgang.",
}
TOPIC = {"en": "VGU information", "vi": "Thông tin VGU", "de": "VGU-Auskunft"}


def evidence_state(observations, documents, pins):
    """Require an unchanged claim-specific passage or a verified equivalent."""
    blocked = {}
    changed = {
        url
        for url, fp in pins.get("documents", {}).items()
        if documents.get(url, {}).get("text") and digest(documents[url]["text"]) != fp
    }
    for key, occurrences in pins["claims"].items():
        reasons = []
        matched = False
        for gid, reference in occurrences.items():
            actual = observations.get(key, {}).get(gid, {})
            if not actual or actual.get("reason"):
                reasons.append(actual.get("reason", "absent"))
            elif actual != reference or not actual["passage"]:
                reasons.append("changed_passage")
            elif actual["url"] in changed and key not in SPECIAL and key not in FEES:
                reasons.append("changed_document")
            else:
                matched = True
        if not matched or "changed_passage" in reasons:
            blocked[key] = sorted(set(reasons)) or ["no_evidence"]
    tables = [tuition(documents.get(url, {}).get("text", "")) for url in pins["tuition"]]
    for idx, key in enumerate(FEES):
        if not any(tables):
            blocked[key] = ["no_intake_table"]
        elif any(t and t[idx] != AMOUNTS[idx] for t in tables):
            blocked[key] = ["changed_or_conflicting_rate"]
        elif key in blocked and all(reason == "unreadable" for reason in blocked[key]):
            # Only a separately pinned table can substitute for an unreadable primary.
            if any(
                t and digest(documents[url]["text"]) == pins["tuition"][url]
                for url, t in zip(pins["tuition"], tables)
            ):
                del blocked[key]
    return blocked


def claims(row):
    return json.loads(row["claim_evidence"] or "[]")


def money(value):
    return re.compile(r"(?<!\d)" + r"[.,\s]?".join(f"{value:,}".split(",")) + r"(?!\d)")


def dependencies(corpus):
    links = defaultdict(set)
    base = {}
    patterns = {}
    for row in corpus.values():
        gid = row["group_id"]
        calc = json.loads(row["calculation"]) if row.get("calculation") else None
        for c in claims(row):
            key = c["claim_id"]
            links[key].add(gid)
            if calc and key != calc["operand_claim"]:
                base[key] = calc["operand_claim"]
            value = c.get("value")
            if isinstance(value, int) and value >= 100000 and str(c.get("unit")).startswith("VND"):
                patterns[key] = money(value)
            if isinstance(value, str) and "@" in value:
                patterns[key] = re.compile(re.escape(value), re.IGNORECASE)
            # Exact repeated source phrases also travel outside their structured rows.
            anchor = c.get("answer_anchor") or ""
            if len(anchor) >= 40:
                patterns[key, anchor] = anchor.casefold()
    # Catch references outside structured claims, including notes and comparative FAQs.
    for row in corpus.values():
        text = " ".join(row[k] or "" for k in ("question", "answer", "note"))
        folded = text.casefold()
        for key, pattern in patterns.items():
            if pattern in folded if isinstance(pattern, str) else pattern.search(text):
                links[key if isinstance(key, str) else key[0]].add(row["group_id"])
    return links, base


def decisions(corpus, reasons, today):
    links, base = dependencies(corpus)
    blocked = {k: list(v) for k, v in reasons.items()}
    for row in corpus.values():
        if row["scope_type"] != "historical" and (
            row["valid_until"]
            and str(row["valid_until"]) < today.isoformat()
            or row["valid_from"]
            and str(row["valid_from"]) > today.isoformat()
        ):
            for c in claims(row):
                blocked[c["claim_id"]] = ["outside_valid_period"]
        if row.get("calculation") and not calculation_valid(json.loads(row["calculation"])):
            raise ValueError("invalid calculation")
    for key in links:
        if key in base and base[key] in blocked:
            blocked[key] = ["base_claim_blocked:" + base[key]]
    by_group = defaultdict(set)
    for key in blocked:
        for gid in links[key]:
            by_group[gid].add(key)
    return blocked, by_group


def preserved(row, keys):
    """Keep only explicitly separable, independently anchored clauses."""
    gid, lang = row["group_id"], row["language"]
    good = [c for c in claims(row) if c["claim_id"] not in keys]
    if keys == {"library_contact_email"} and good:
        # Keep independent instructions if their exact anchors survive redaction.
        replacement = {
            "vi": "trang liên hệ thư viện",
            "en": "the library contact page",
            "de": "die Kontaktseite der Bibliothek",
        }[lang]
        clean = row["answer"].replace("library@vgu.edu.vn", replacement)
        if all(contains_anchor(clean, c["answer_anchor"]) for c in good):
            return clean, good
    if gid.startswith(("cse_059_", "cse_157_")) and keys.intersection(FEES):
        retained = [
            c
            for c in good
            if c["claim_id"]
            in {"cse_2025_fixed_semester_rate", "cse_domestic_2025", "cse_international_2025"}
        ]
        if retained and (gid.startswith("cse_059_") or len(retained) == 2):
            return row["answer"].split(". ", 1)[0] + ".", retained
    if gid.startswith("cse_175_") and keys == {"main_2026_diem_san_floors"}:
        # Separate the dated application floors from final cutoffs and later rounds.
        prefix = {
            "en": "An application floor is not a final admission cutoff. The CSE main-round figures could not be verified.",
            "vi": "Điểm sàn nhận hồ sơ không phải điểm chuẩn trúng tuyển. Chưa xác minh được số liệu đợt chính ngành CSE.",
            "de": "Eine Bewerbungsschwelle ist keine endgültige Zulassungsgrenze. Die Werte der CSE-Hauptrunde sind nicht bestätigt.",
        }[lang]
        last = row["answer"].rsplit(". ", 1)[-1]
        return prefix + " " + last, [
            c for c in good if c["claim_id"] == "supplement_2026_m5_threshold"
        ]
    return "", []


def project(row, keys, today):
    out = dict(row)
    out.update(
        source_checked_at=today.isoformat(),
        review_due=(today + timedelta(days=review_interval(row, today))).isoformat(),
    )
    if not keys:
        return out
    lang = row["language"]
    text, keep = preserved(row, keys)
    note = NOTICE[lang]
    # Topic labels contain no original claim text or numbers from the question.
    label = (
        TOPIC[lang] + " · " + row["category"].replace("_", " ") + " · " + row["id"].split("_")[1]
    )
    if not text:
        out["question"] = label
        text = label + " — " + note
    else:
        text = note + " " + text
    out.update(
        answer=text,
        note=note,
        verification_status="CONDITIONAL",
        status="needs_confirmation",
        calculation=None,
        last_verified=None,
        last_reviewed=None,
        review_evidence=None,
        year=None,
        claim_evidence=json.dumps(keep, ensure_ascii=False),
        source_locator="Automated quarantine",
        source_title="VGU",
    )
    if keep and len({c["url"] for c in keep}) == 1:
        out["source"] = keep[0]["url"]
        out["secondary_source"] = None
    return out


def projected_reference(corpus, report):
    """Check every served field against the authorized projection before using archived offsets."""
    from validate import binary_sha256, read_corpus

    if report["master_sha256"] != binary_sha256(MASTER):
        raise ValueError("maintenance source changed")
    master, _ = read_corpus(MASTER)
    day = date.fromisoformat(report["checked_at"])
    blocked, groups = decisions(master, report["reasons"], day)
    if blocked != report["blocked"] or set(master) != set(corpus):
        raise ValueError("inconsistent decision report")
    for rid, row in master.items():
        expected = project(row, groups.get(row["group_id"]), day)
        if expected != corpus[rid]:
            raise ValueError(f"unauthorized projection change in {rid}")
    return master
