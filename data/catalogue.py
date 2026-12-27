"""Consistency checks for the non-serving course index and the served master."""

import json
from collections import Counter
from urllib.parse import urldefrag

from validate import DATA, LANGUAGES, binary_sha256, normalized, require


def inspect_catalogue(rows, pins, data=DATA):
    path = data / "maintenance/master/curriculum.json"
    inventory = data / "eval/first_year_inventory.jsonl"
    for file, key in [(path, "curriculum"), (inventory, "foundation_inventory")]:
        require(binary_sha256(file) == pins[key], f"Untracked changes in {file.name}")
    book = json.loads(path.read_text(encoding="utf-8"))
    require(data / book["foundation"] == inventory, "Unknown FY inventory")
    urls = pins["documents"]
    for key in ("edition", "alternative", "structure", "branch_decision"):
        require(book[key] in urls, f"Missing source for {key}")
    fy = list(map(json.loads, inventory.read_text(encoding="utf-8").splitlines()))
    for item in fy:
        for field in ("source_url", "secondary_url"):
            if item.get(field):
                require(urldefrag(item[field])[0] in urls, item["official_name_en"])
        require(item["confidence"] and item["source_locator"], "FY evidence required")
    slots, codes, groups = {}, set(), set()
    for item in book["modules"]:
        gid, code, term = item["group"], item["code"], item["semester"]
        require(gid not in groups and code not in codes, "Duplicate module")
        groups.add(gid)
        codes.add(code)
        require(
            term in range(1, 7) and item["standard_year"] == 2 + (term - 1) // 2,
            f"Year mapping {code}",
        )
        require(item["ects"] * 30 == item["academic_hours"], f"Workload {code}")
        slot = item["slot"]
        require(slot == code.split(".")[0], f"Slot {code}")
        require(("." in code) == (item["pathway"] == "elective option"), code)
        value = (term, item["ects"])
        require(slots.setdefault(slot, value) == value, f"Slot credit conflict {slot}")
        require(set(item["outcomes"]) == LANGUAGES, f"Missing outcome {code}")
        for lang, outcome in item["outcomes"].items():
            r = rows[gid + "_" + lang]
            (claim,) = json.loads(r["claim_evidence"])
            require(
                claim["url"] == book["edition"] == r["source"]
                and claim["source_anchor"] == item["anchor"]
                and gid in pins["claims"][claim["claim_id"]],
                f"Evidence drift {code}",
            )
            require(
                code in r["question"]
                and outcome in r["answer"]
                and f"{item['ects']} ECTS" in r["answer"]
                and len(normalized(outcome).split()) >= 4
                and normalized(outcome) != normalized(item["name"]),
                f"Learning content {code}",
            )
    require(
        groups
        == {
            r["group_id"]
            for r in rows.values()
            if r["intent"].startswith("study_61cse")
        },
        "Orphaned module",
    )
    credits = Counter()
    for term, value in slots.values():
        credits[term] += value
    require(credits == {term: 30 for term in range(1, 7)}, "Expected six 30 ECTS terms")
    for course in book["branch"]:
        row = rows[course["group"] + "_en"]
        require(
            course["source"] in urls
            and course["source"]
            in {row["source"], row["secondary_source"]}
            | {c["url"] for c in json.loads(row["claim_evidence"])},
            course["name"],
        )
    return dict(
        foundation_listings=len(fy),
        descriptions=len(groups),
        slots=len(slots),
        branch_options=len(book["branch"]),
        credits_by_term=dict(credits),
    )


def branch_dependencies(rows, pins, documents, state):
    """Any sheet alone is insufficient proof of a CSE offering."""
    from evidence import digest
    from quarantine import claims

    book = json.loads((DATA / "maintenance/master/curriculum.json").read_text())

    def matches(url):
        return digest(documents.get(url, {}).get("text", "")) == pins["documents"][url]

    if not all(matches(book[k]) for k in ("structure", "branch_decision")):
        for item in book["branch"]:
            for claim in claims(rows[item["group"] + "_en"]):
                state.setdefault(claim["claim_id"], []).append("unverified_branch")
