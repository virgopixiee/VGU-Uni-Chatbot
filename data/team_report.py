"""Create a static, aggregate-only maintenance report from checked public data."""

import argparse
import json
from html import escape
from pathlib import Path

from integrity import PRIVATE, audit
from local_pilot import read
from local_pilot import summary as pilot_summary
from validate import DATA, require


def txt(s):
    return escape(str(s))


def table(head, rows):
    return (
        '<div class="scroll"><table><thead><tr>'
        + "".join("<th>" + txt(h) + "</th>" for h in head)
        + "</tr></thead><tbody>"
        + "".join(
            "<tr>" + "".join("<td>" + txt(c) + "</td>" for c in row) + "</tr>"
            for row in rows
        )
        + "</tbody></table></div>"
    )


def report(vary=None, pilot=None):
    state = audit()
    logs = DATA / "eval/reports"
    load = lambda p: json.loads(p.read_text(encoding="utf8"))
    old = load(logs / "team_baseline.json")
    gates = load(logs / "release.json")
    m = load(DATA / "maintenance/report.json")
    doc = load(DATA / "maintenance/master/curriculum.json")
    failed = {r["case_id"] for r in m["failures"]}
    previous = set(old["diagnostics"])
    flags = [a for a in state["alerts"] if a[0] != "similar_title"]
    page = [
        """<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline'">
    <title>VGU · Data review</title><style>
    body{background:#f5f6f3;color:#152f3c;font:16px/1.5 system-ui;margin:auto;max-width:1060px;padding:3vw}
    h1{font-size:clamp(30px,5vw,52px);margin:12px 0;letter-spacing:-.04em}
    h2{margin:34px 0 10px;letter-spacing:-.025em}p{max-width:83ch}
    .metrics,.gates{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(186px,100%),1fr));gap:9px}
    .metrics div,.gates div,details{padding:16px;border-radius:12px;background:white;border:1px solid #dee5e4}
    b{display:block;font-size:27px}small{font-weight:700;letter-spacing:.05em}
    .gates .fail{background:#fee8de;color:#862c0b}.gates .pass{background:#dcf4eb;color:#154e40}
    .scroll{overflow:auto}table{width:100%;border-collapse:collapse;text-align:left;background:white}
    th,td{padding:8px 12px;border-bottom:1px solid #dbe4e4}th{background:#183f51;color:white}
    details{margin-top:10px;overflow-wrap:anywhere}summary{cursor:pointer;font-weight:650}
    </style><body><small>VGU &nbsp; / &nbsp; DATA TEAM &nbsp; / &nbsp; PUBLIC SNAPSHOT</small>""",
        f"<h1>Knowledge and release review</h1><p>Evidence checked {txt(state['checked'])} · Workbook {state['workbook'][:12]} · Revision comparison {old['commit'][:8]}</p>",
    ]
    metrics = [
        ("Records", state["records"]),
        ("Served pages", state["pages"]),
        ("Claims", state["claims"]),
        ("Sources checked", sum(state["sources"].values())),
        ("Matrix diagnostics", len(failed)),
    ]
    page.append(
        '<section class="metrics">'
        + "".join(f"<div>{k}<b>{v}</b></div>" for k, v in metrics)
        + "</section>"
    )
    page.append('<h2>Release checks</h2><section class="gates">')
    for k, ok in gates["gates"].items():
        page.append(
            f'<div class="{"pass" if ok else "fail"}">{txt(k.replace("_", " "))}<strong> · {"PASS" if ok else "BLOCKED"}</strong></div>'
        )
    page.append(
        "</section><p>Automated evidence and retrieval checks cannot certify the generated answer. Keep release blocked while any gate fails.</p>"
    )
    page.append("<h2>Evidence health</h2>")
    page.append(
        table(
            ["Indicator", "Snapshot"],
            [
                ("Source states", str(dict(state["sources"]))),
                ("Changed sources", state["changed"]),
                ("Claim states", str(dict(state["states"]))),
                ("Historical groups", state["historical"]),
                ("Withheld groups", len(state["quarantined"])),
                ("Blocked claims", len(state["blocked"])),
                ("Restored groups this refresh", len(m["restored"])),
                ("FY topics withheld", len(m["year1_withheld"])),
                ("Review due within 30 days", len(state["review_30d"])),
                ("Translation review signals", len(flags)),
                ("Similar title pairs", len(state["alerts"]) - len(flags)),
            ],
        )
    )
    for label, values in [
        ("Review deadlines", state["review_30d"]),
        ("Withheld groups", state["quarantined"]),
        ("Heuristics only · inspect before editing", state["alerts"]),
    ]:
        page.append(
            "<details><summary>"
            + label
            + "</summary>"
            + ("<br>".join(map(txt, values)) or "None")
            + "</details>"
        )
    c = state["catalogue"]
    page.append(
        f"<h2>Curriculum</h2><p>{c['foundation_listings']} university-wide Foundation listings · {state['fy_topics']} bilingual guide topics · {c['descriptions']} module descriptions for {c['slots']} slots · {c['branch_options']} separate IC options. Availability depends on the cohort. The index includes withheld topics for maintenance.</p>"
    )
    for year in (2, 3, 4):
        items = [i for i in doc["modules"] if i["standard_year"] == year]
        page.append(
            f"<details><summary>Standard year {year} · {len(items)} descriptions</summary>"
            + table(
                ["Code", "Module", "Term", "ECTS", "Pathway"],
                [
                    (i["code"], i["name"], i["semester"], i["ects"], i["pathway"])
                    for i in items
                ],
            )
            + "</details>"
        )
    page.append(
        "<h2>Public retrieval</h2><p>Answerable cases with all required spans in six excerpts. Development was expanded. German is offline only.</p>"
    )
    page.append(
        table(
            ["Suite", "Language", "Prior", "Now"],
            [
                (s, l, "%d/%d" % tuple(old["suites"][s][l]), "%d/%d" % tuple(pair))
                for s, langs in m["scores"].items()
                for l, pair in langs.items()
            ],
        )
    )
    page.append(
        f"<p>Matrix failures {len(previous)} → {len(failed)}. New {len(failed - previous)}. Resolved flags {len(previous - failed)}. Critical shuffle differences {len(old['order'])} → {len(gates['critical_order_sensitive_cases'])}. Public expectations changed where sources corrected the premise.</p>"
    )
    page.append(
        "<details><summary>New matrix IDs and maintenance losses</summary>"
        + txt(sorted(failed - previous))
        + txt(sorted(m["losses"]))
        + "</details>"
    )
    if vary:
        stress = load(vary)
        require(
            stress["workbook"] == state["workbook"] and "impact" not in stress,
            "Need full matching variation suite",
        )
        page.append(
            f"<h2>Generated stress questions</h2><p>{int(stress['count'])} variants from {int(stress['seeds'])} seeds. Equal-weight intent score {float(stress['macro_intent_hit']):.1%}. {int(stress['order_changes'])} outcome changes on reversal. A language switch is scored against the seed language. Guide paraphrases require review.</p>"
        )
        for key in ["language", "family", "topic"]:
            page.append(
                table(
                    [
                        key.title(),
                        "Hit",
                        "Route",
                        "Miss",
                        "Competing",
                        "Guide review",
                        "Unscored boundary",
                    ],
                    [
                        (
                            name,
                            *[
                                counts.get(k, 0)
                                for k in (
                                    "hit",
                                    "route",
                                    "miss",
                                    "competitor",
                                    "guide_review",
                                )
                            ],
                            counts.get("adjacent", 0)
                            + counts.get("needs_abstention_check", 0),
                        )
                        for name, counts in stress[key].items()
                    ],
                )
            )
    if pilot:
        rows = []
        for path in pilot:
            result = read(path)
            summary = pilot_summary(result)
            wb = result["identity"]["files"]["data/curated/knowledge_base_v4.xlsx"]
            rows.append(
                (
                    "matching" if wb == state["workbook"] else "other build",
                    int(summary["calls"]),
                    round(float(summary["elapsed_seconds"]), 1),
                    int(summary["total_tokens"]),
                    int(summary["status"].get("ok", 0)),
                )
            )
        page.append(
            "<h2>Targeted local diagnostics</h2><p>Completed responses measure availability only. Inspect correctness separately.</p>"
            + table(
                ["Workbook", "Calls", "Seconds", "Reported tokens", "Completed"], rows
            )
        )
    page.append(
        "<h2>Investigation order</h2><ol><li>Restore blocked evidence and inspect expiring material.</li><li>Check competing evidence, mixed languages and condition-sensitive retrieval.</li><li>Check numerical comparisons, deadlines and citations in actual responses. Require independent assurance.</li></ol></body></html>"
    )
    html = "\n".join(page)
    require(
        not PRIVATE.search(html) and "http://" not in html and "https://" not in html,
        "Nonportable output",
    )
    return html


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--variations", type=Path)
    p.add_argument("--pilot", type=Path, action="append")
    args = p.parse_args()
    args.out.write_text(report(args.variations, args.pilot), encoding="utf8")
