"""Layer A. Cross-file checks of the current snapshot, without network or inference."""

import argparse
import json
import re
from collections import Counter
from datetime import date, timedelta
from itertools import combinations
from pathlib import Path

from catalogue import inspect_catalogue
from maintain import load, scan
from quality import calculation_valid, quality_issues
from quarantine import MASTER, claims, projected_reference
from validate import (
    DATA,
    WORKBOOK,
    binary_sha256,
    canonical_text_sha256,
    normalized,
    read_corpus,
    require,
    validate_evaluation,
)

PRIVATE = re.compile(
    r"(?i)(?:/(?:users|home|private/var|var/folders)/|[a-z]:\\users\\|"
    r"jsessionid=|(?:api[_-]?key|password|access_token)\s*[=:]\s*\S{8,}|"
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|ghp_[A-Za-z0-9]{30,})"
)


def parity(master, served, pins, manifest):
    require(set(master) == set(served), "Projection inventory changed")
    used = set()
    indexed = set()
    for rid, r in master.items():
        require(
            not PRIVATE.search(json.dumps(r, ensure_ascii=False)),
            f"Sensitive field {rid}",
        )
        for c in claims(r):
            k = c["claim_id"]
            require(
                c["url"] in pins["documents"]
                and pins["claims"][k][r["group_id"]]["url"] == c["url"],
                f"Dependency {rid}",
            )
            used.add(k)
            indexed.add((k, r["group_id"]))
        if r["calculation"]:
            calc = json.loads(r["calculation"])
            require(
                calculation_valid(calc) and calc["unit"] and calc["assumptions"], rid
            )
            require(calc["operand_claim"] in pins["claims"], "Unregistered operand")
    require(used == set(pins["claims"]), "Claim inventory drift")
    require(
        indexed == {(k, g) for k, v in pins["claims"].items() for g in v},
        "Dangling dependency",
    )
    require(
        not (
            set(manifest["blocked"])
            & {c["claim_id"] for r in served.values() for c in claims(r)}
        ),
        "Blocked claim in output",
    )


def candidates(groups):
    """Only triage. A keyword or title match cannot establish a contradiction."""
    patterns = [
        ("negation", r"\b(no|not|never|cannot|không|chưa|kein\w*|nicht)\b"),
        ("exception", r"\b(except\w*|unless|trừ|ngoại lệ|außer|ausnahme\w*)\b"),
        ("qualification", r"\b(may|could|depends|có thể|tùy|kann|können|abhängig)\b"),
    ]
    alerts = []
    titles = []
    for gid, rs in groups.items():
        for kind, pattern in patterns:
            if len({bool(re.search(pattern, r["answer"], re.I)) for r in rs}) > 1:
                alerts.append([kind, gid])
        titles.extend(
            (gid, r["language"], set(normalized(r["question"]).split())) for r in rs
        )
    for (a, x, u), (b, y, v) in combinations(titles, 2):
        if x == y and len(u & v) >= 4 and len(u & v) / len(u | v) >= 0.72:
            alerts.append(["similar_title", a, b, x])
    return alerts


def audit():
    from run_live_eval import check_pages_parity

    root = DATA / "maintenance"
    ev = DATA / "eval"
    logs = ev / "reports"
    pins = load(root / "evidence.json")
    m = load(root / "current.json")
    master, groups = read_corpus(MASTER)
    served, output = read_corpus()
    book = binary_sha256(WORKBOOK)
    require(
        m["master_sha256"] == binary_sha256(MASTER) == pins["master"], "Master mismatch"
    )
    require(m["workbook_sha256"] == book, "Reproject workbook")
    require(projected_reference(served, m) == master, "Master comparison")
    parity(master, served, pins, m)
    require(not quality_issues(served, output), "Run strict validation")
    require(
        binary_sha256(ev / "source_anchors.json") == pins["anchors"], "Source anchors"
    )
    validate_evaluation(served, output)
    catalogue = inspect_catalogue(master, pins)
    guide = load(DATA / "year1.json")
    source = root / "master/year1.json"
    require(canonical_text_sha256(source) == pins["year1"], "FY master")
    require(
        canonical_text_sha256(DATA / "year1.json") == m["year1"]["guide_sha256"],
        "FY changed",
    )
    original = load(source)
    for key, topic in list(original["topics"].items()):
        deps = topic.pop("groups")
        if key in m["year1"]["withheld"]:
            del original["topics"][key]
        else:
            require(not set(deps) & set(m["quarantined_groups"]), f"Withheld FY {key}")
    require(original == guide, "Unexpected guide projection")
    pages = load(DATA / "pages.json")
    require(check_pages_parity(DATA / "pages.json")["parity_ok"], "Rebuild pages")
    require(
        canonical_text_sha256(DATA / "pages.json") == m["year1"]["pages_sha256"],
        "Index mismatch",
    )
    scan(
        master,
        served,
        pages + [{"text": json.dumps(guide, ensure_ascii=False)}],
        m["blocked"],
        m["quarantined_groups"],
    )
    for f in (logs / "source_audit.json", logs / "release.json", root / "report.json"):
        require(load(f)["workbook_sha256"] == book, "Stale " + f.name)
    audit = load(logs / "source_audit.json")
    require(audit["checked_at"] == m["checked_at"], "Source snapshot date")
    require(
        {s["url"] for s in audit["sources"]} == set(pins["documents"]),
        "Source inventory",
    )
    states = list(map(json.loads, (ev / "claim_state.jsonl").read_text().splitlines()))
    active = {c["claim_id"] for r in served.values() for c in claims(r)}
    require(
        len(states) == len(active) and {s["claim_key"] for s in states} == active,
        "Claim state",
    )
    require(all(not s["blocking_reasons"] for s in states), "Blocked active claim")
    for suite, digest in load(root / "baseline.json")["fixtures"].items():
        require(
            binary_sha256(ev / (suite + ".jsonl")) == digest, f"Fixture drift {suite}"
        )
    for file in (
        root / "master/curriculum.json",
        source,
        ev / "first_year_inventory.jsonl",
        DATA / "pilot.jsonl",
    ):
        require(not PRIVATE.search(file.read_text()), "Sensitive supplementary input")
    soon = (date.today() + timedelta(days=30)).isoformat()
    return dict(
        workbook=book,
        records=len(master),
        groups=len(groups),
        pages=len(pages),
        claims=len(pins["claims"]),
        states=Counter(s["resolution"] for s in states),
        sources=Counter(s["state"] for s in audit["sources"]),
        changed=sum(bool(s["changed"]) for s in audit["sources"]),
        checked=m["checked_at"],
        catalogue=catalogue,
        fy_topics=len(guide["topics"]),
        quarantined=m["quarantined_groups"],
        blocked=m["blocked"],
        review_30d=sorted(g for g, v in output.items() if v[0]["review_due"] <= soon),
        historical=sum(v[0]["scope_type"] == "historical" for v in output.values()),
        alerts=candidates(groups),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    result = audit()
    if args.out:
        args.out.write_text(json.dumps(result, indent=2) + "\n")
    print({k: v for k, v in result.items() if k not in ("alerts", "review_30d")})
    print(len(result["alerts"]), "heuristic prompts for investigation")
