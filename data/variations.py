"""Offline stress diagnostics on public development evidence. No inference."""

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from evaluate import claim_matches
from quarantine import MASTER, dependencies
from validate import DATA, WORKBOOK, binary_sha256, normalized, read_cases, read_corpus

sys.path.insert(0, str(DATA.parent))
os.environ.update(
    PYTHON_DOTENV_DISABLED="1",
    LLM_PROVIDER="ollama",
    PAGES_DATA_FILE=str(DATA / "pages.json"),
)
import main
from backend.search import _fold

# Substitute one term only, without changing year, amount or eligibility.
TERMS = [
    ("tuition", "học phí"),
    ("scholarship", "học bổng"),
    ("semester", "học kỳ"),
    ("dormitory", "ký túc xá"),
    ("dorm", "KTX"),
    ("application", "hồ sơ"),
    ("admission", "tuyển sinh"),
    ("exchange", "trao đổi"),
    ("library", "thư viện"),
    ("course", "môn học"),
    ("internship", "thực tập"),
    ("thesis", "khóa luận"),
    ("deadline", "hạn chót"),
    ("exam", "kỳ thi"),
    ("computer science", "khoa học máy tính"),
    ("student", "sinh viên"),
    ("programming", "lập trình"),
    ("foundation year", "năm dự bị"),
    ("university", "trường đại học"),
    ("graduation", "tốt nghiệp"),
    ("program", "chương trình"),
    ("requirements", "yêu cầu"),
    ("english", "tiếng Anh"),
    ("germany", "Đức"),
]
SHORT = [
    ("Vietnamese-German University", "VGU"),
    ("Computer Science", "CSE"),
    ("foundation year", "FY"),
    ("ký túc xá", "KTX"),
    ("sinh viên", "SV"),
    ("đại học", "ĐH"),
    ("học kỳ", "HK"),
    ("chương trình", "CT"),
    ("công nghệ thông tin", "CNTT"),
    ("bảo hiểm y tế", "BHYT"),
    ("đăng ký", "đk"),
    ("không", "ko"),
    ("được", "đc"),
    ("information", "info"),
    ("dormitory", "dorm"),
    ("international", "intl"),
    ("mathematics", "maths"),
]


def replace_one(text, pairs):
    for term, alt in pairs:
        new, n = re.subn(
            r"(?<!\w)" + re.escape(term) + r"(?!\w)", alt, text, count=1, flags=re.I
        )
        if n:
            return new


def variants(case):
    q = case["question"]
    vi = case["language"] == "vi"
    if vi:
        yield "unaccented", _fold(q), []
    yield "short", replace_one(q, SHORT), []
    yield "mixed", replace_one(q, [(b, a) for a, b in TERMS] if vi else TERMS), []
    if not vi:
        # Only change a long word, never numbers, codes or a negation.
        match = re.search(r"\b[a-z]{7,}\b", q)
        if match:
            i = match.start() + 3
            yield "typing", q[:i] + q[i + 1] + q[i] + q[i + 2 :], []
    if case.get("query_type") == "cross_chunk":
        yield (
            "parent",
            ("Phụ huynh hỏi giúp con. " if vi else "I am asking for my child. ") + q,
            [],
        )


def generate():
    book = json.loads((DATA / "maintenance/master/curriculum.json").read_text())
    seeds = [c for c in read_cases("development") if c["language"] in ("en", "vi")]
    seen = {normalized(c["question"]) for c in seeds}

    def emit(case, family, q, history):
        if not q or len(q) > 1000:
            return
        key = normalized(q) + "|".join(history)
        if key in seen:
            return
        seen.add(key)
        yield dict(case, question=q, family=family, history=history)

    for c in seeds:
        for args in variants(c):
            yield from emit(c, *args)
        if not c["query_id"].startswith("guide_"):
            continue
        # Retain difficult initial phrasings separately from authored release suites.
        gid = c["target_group"]
        lang = c["language"]
        if "_study_61" not in gid:
            continue

        m = next(m for m in book["modules"] if m["group"] == gid)
        if lang == "vi":
            yield from emit(c, "alias", f"Môn {m['aliases'][1]} học gì vậy ad?", [])
            yield from emit(
                c, "code", f"Giải thích giúp mình {m['code']} được không?", []
            )
            yield from emit(
                c, "informal", f"Cho em hỏi về {m['aliases'][0]} với ạ?", []
            )
            yield from emit(
                c, "follow_up", "Môn đó học gì?", [f"Em đang tìm hiểu môn {m['name']}."]
            )
        else:
            yield from emit(c, "alias", f"What do you study in {m['aliases'][1]}?", [])
            yield from emit(
                c, "code", f"Can you explain {m['code']} in plain language?", []
            )
            yield from emit(c, "informal", f"What should I know about {m['name']}?", [])
            yield from emit(
                c,
                "follow_up",
                "What would I learn in that course?",
                [f"I am considering {m['name']}."],
            )


def impact(key):
    rows, _ = read_corpus(MASTER)
    links, bases = dependencies(rows)
    if key not in links:
        raise ValueError("Unknown claim")
    keys = {key}
    while True:
        more = {k for k, b in bases.items() if b in keys} - keys
        if not more:
            break
        keys.update(more)
    groups = set().union(*(links[k] for k in keys))
    records = {k for k, v in rows.items() if v["group_id"] in groups}
    suites = {}
    for name in (
        "eval",
        "acceptance",
        "development",
        "decision_matrix",
        "saturation_round_1",
        "saturation_round_2",
        "cross_year_live_audit",
    ):
        cases = map(
            json.loads, (DATA / "eval" / (name + ".jsonl")).read_text().splitlines()
        )
        suites[name] = [
            c.get("query_id")
            or c.get("matrix_id")
            or c.get("prompt_id")
            or c.get("case_id")
            for c in cases
            if related(c, groups, records)
        ]
    return dict(
        claims=sorted(keys),
        groups=sorted(groups),
        records=sorted(records),
        calculations=[k for k in sorted(records) if rows[k].get("calculation")],
        cases=suites,
    )


def related(c, groups, records):
    return (
        c.get("target_group") in groups
        or groups.intersection(c.get("acceptable_groups", []))
        or records.intersection(c.get("hard_negatives", []))
        or any(g["doc_id"] in records for g in c.get("gold", []))
    )


def score(cases):
    corpus, _ = read_corpus()
    index = {(v["language"], v["question"]): k for k, v in corpus.items()}
    main.load_index()
    if len(main.pages) * 3 != len(corpus) * 2:
        raise ValueError("Incorrect page count")
    for p in main.pages:
        row = corpus[index[p.lang, p.title]]
        if not p.text.startswith(p.title + "\n" + row["answer"]):
            raise ValueError("Rebuild pages")
    original = main.pages_by_lang
    reverse = {k: list(reversed(v)) for k, v in original.items()}
    for c in cases:
        ranks = []
        for order in (original, reverse):
            main.pages_by_lang = order
            lang, hits = main.find_sources(c["question"], c["history"])
            evidence = [
                (
                    index.get(
                        (h.page.lang, h.page.title),
                        "guide/" + getattr(h, "topic", "unknown"),
                    ),
                    normalized(h.excerpt),
                )
                for h in hits
            ]
            ids = [k for k, _ in evidence]
            negative = bool(ids and ids[0] in c["hard_negatives"])
            if lang != c["language"]:
                outcome = "route"
            elif c["answerability"] != "answerable":
                outcome = "adjacent" if negative else "needs_abstention_check"
            elif negative:
                outcome = "competitor"
            elif all(
                claim_matches(
                    c.get("claims") or [{"alternatives": [g]} for g in c["gold"]],
                    evidence,
                )
            ):
                outcome = "hit"
            else:
                outcome = (
                    "guide_review"
                    if any(k.startswith("guide/") for k in ids)
                    else "miss"
                )
            ranks.append((outcome, ids, lang))
        main.pages_by_lang = original
        first, other = ranks
        yield dict(
            seed=c["query_id"],
            intent=c.get("target_group") or c.get("scenario_id") or c["query_id"],
            question=c["question"],
            history=c["history"],
            family=c["family"],
            language=c["language"],
            topic=c["topic"],
            risk="critical" if c.get("critical") else "other",
            expected=c["expected_behavior"],
            groups=c["acceptable_groups"],
            outcome=first[0],
            ranked=first[1],
            route=first[2],
            reverse=other[0],
            order_change=first[0] != other[0],
            top_change=first[1][:1] != other[1][:1],
        )


def summarize(rows):
    summary = dict(
        count=len(rows),
        seeds=len({r["seed"] for r in rows}),
        intents=len({r["intent"] for r in rows}),
        order_changes=sum(r["order_change"] for r in rows),
        first_changes=sum(r["top_change"] for r in rows),
        outcomes=Counter(r["outcome"] for r in rows),
    )
    for field in ("language", "topic", "risk", "family", "intent"):
        by = defaultdict(Counter)
        for r in rows:
            by[r[field]][r["outcome"]] += 1
        summary[field] = dict(sorted(by.items()))
    scores = []
    answerable = defaultdict(Counter)
    for r in rows:
        if r["expected"] == "answer":
            answerable[r["intent"]][r["outcome"]] += 1
    summary["answerable_intents"] = len(answerable)
    summary["answerable"] = sum(sum(v.values()) for v in answerable.values())
    for counter in answerable.values():
        denom = (
            sum(counter.values())
            - counter["adjacent"]
            - counter["needs_abstention_check"]
        )
        if denom:
            scores.append(counter["hit"] / denom)
    summary["macro_intent_hit"] = (
        round(sum(scores) / len(scores), 5) if scores else None
    )
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--claim")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--plan", action="store_true")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    candidates = list(generate())
    report = dict(
        workbook=binary_sha256(WORKBOOK), source="public development variants"
    )
    if a.claim:
        subset = impact(a.claim)
        report["impact"] = subset
        candidates = [
            c for c in candidates if c["query_id"] in subset["cases"]["development"]
        ]
    report["planned"] = len(candidates)
    if not a.plan:
        results = list(score(candidates))
        report.update(summarize(results))
        (a.out / "variations.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results)
        )
    (a.out / ("plan.json" if a.plan else "variations.json")).write_text(
        json.dumps(report, indent=2)
    )
    print({k: v for k, v in report.items() if not isinstance(v, dict)})
