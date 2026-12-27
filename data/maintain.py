"""One command for unattended data maintenance. No Git or deployment actions."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from openpyxl import load_workbook

from audit_sources import evaluate_claim_state, write_claim_state
from catalogue import branch_dependencies, inspect_catalogue
from evidence import collect, digest, observe
from quarantine import (
    MASTER,
    ROOT,
    claims,
    decisions,
    evidence_state,
    money,
    project,
    projected_reference,
)
from validate import (
    DATA,
    WORKBOOK,
    binary_sha256,
    canonical_text_sha256,
    normalized,
    read_cases,
    read_corpus,
)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, obj):
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def write_book(path, rows):
    book = load_workbook(MASTER)
    headers = [c.value for c in book.active[1]]
    for cells in book.active.iter_rows(min_row=2):
        record = rows[cells[0].value]
        for col, cell in zip(headers, cells):
            cell.value = record[col]
    # Identical input and date must produce identical hashes (including ZIP metadata).
    import re

    with tempfile.TemporaryFile() as f:
        book.save(f)
        with ZipFile(f) as src, ZipFile(path, "w") as dst:
            for name in src.namelist():
                body = src.read(name)
                if name == "docProps/core.xml":
                    body = re.sub(
                        rb"(<dcterms:modified[^>]*>)[^<]+", rb"\g<1>2000-01-01T00:00:00Z", body
                    )
                dst.writestr(ZipInfo(name), body, compress_type=ZIP_DEFLATED)


def replace_all(files):
    """Same-directory atomic file replacements, workbook last. Undo partial errors."""
    prior = {}

    def put(path, body):
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            temp = Path(f.name)
            try:
                f.write(body)
                f.flush()
                os.fsync(f.fileno())
                f.close()
                os.replace(temp, path)
            finally:
                temp.unlink(missing_ok=True)

    try:
        for source, target in files:
            body = source.read_bytes()
            old = target.read_bytes() if target.exists() else None
            if old != body:
                put(target, body)
                prior[target] = old
    except BaseException:
        for target, old in reversed(prior.items()):
            if old is None:
                target.unlink(missing_ok=True)
            else:
                put(target, old)
        raise


def stage(root):
    for folder in ("data", "backend", "scripts"):
        shutil.copytree(
            DATA.parent / folder,
            root / folder,
            ignore=shutil.ignore_patterns(
                "__pycache__", ".DS_Store", "*.pyc", ".maintenance.lock", "exploratory-results"
            ),
        )
    shutil.copyfile(DATA.parent / "main.py", root / "main.py")


def check(root, *args, expected=(0,)):
    result = subprocess.run(
        [sys.executable, "-B", *args], cwd=root, text=True, capture_output=True, check=False, timeout=480
    )
    if result.returncode not in expected:
        raise RuntimeError(" ".join(args) + " failed\n" + (result.stdout + result.stderr)[-1700:])
    return result.stdout


def project_year1(data, manifest, regulation_ok):
    """Rebuild from approved summaries, never from a prior filtered copy."""
    source = data / "maintenance/master/year1.json"
    pins = load(data / "maintenance/evidence.json")
    if canonical_text_sha256(source) != pins["year1"]:
        raise ValueError("Year 1 source changed without an updated evidence pin")
    guide = load(source)
    if guide["regulation"] not in pins["documents"]:
        raise ValueError("Unpinned Year 1 regulation")
    known = {gid for entries in pins["claims"].values() for gid in entries}
    withheld = {}
    for key, topic in list(guide["topics"].items()):
        dependencies = set(topic.pop("groups"))
        if not dependencies or not dependencies <= known:
            raise ValueError(f"Invalid Year 1 dependencies: {key}")
        reasons = sorted(dependencies.intersection(manifest["quarantined_groups"]))
        if topic["pages"] and not regulation_ok:
            reasons.append("unverified_regulation")
        if reasons:
            withheld[key] = reasons
            del guide["topics"][key]
    target = data / "year1.json"
    save(target, guide)
    manifest["year1"] = dict(
        withheld=withheld,
        guide_sha256=canonical_text_sha256(target),
        pages_sha256=canonical_text_sha256(data / "pages.json"),
    )


def build_candidate(root, corpus, state, today, observations, previous, *, regulation_ok=False):
    data = root / "data"
    report = data / "maintenance/current.json"
    book = data / "curated" / WORKBOOK.name
    blocked, groups = decisions(corpus, state, today)
    projected = {rid: project(r, groups.get(r["group_id"]), today) for rid, r in corpus.items()}
    withheld = defaultdict(set)
    for rid, row in projected.items():
        old = {c["claim_id"] for c in claims(corpus[rid])}
        for key in old - {c["claim_id"] for c in claims(row)}:
            withheld[key].add(row["group_id"])
    write_book(book, projected)
    actual, actual_groups = read_corpus(book)
    manifest = dict(
        checked_at=today.isoformat(),
        master_sha256=binary_sha256(MASTER),
        workbook_sha256=binary_sha256(book),
        reasons=state,
        blocked=blocked,
        withheld_groups={k: sorted(v) for k, v in withheld.items()},
        quarantined_groups=sorted(groups),
    )
    projected_reference(actual, manifest)
    # Rebuild structured evidence for the actual served subset. Keep the full
    # dependency index in the master and the unavailable keys in the manifest.
    checks = {
        key: next((v for v in m.values() if not v["reason"]), None)
        for key, m in observations.items()
        if key not in blocked
    }
    records = evaluate_claim_state(
        actual,
        actual_groups,
        {"checked_at": today.isoformat()},
        {},
        today=today,
        workbook_sha256=binary_sha256(book),
        passage_checks=checks,
    )
    for rec in records:
        if rec["blocking_reasons"]:
            raise ValueError(f"invalid claim {rec['claim_key']}: {rec['blocking_reasons']}")
    write_claim_state(records, data / "eval/claim_state.jsonl")
    template = data / "eval/holdout_review_template.json"
    blank = load(template)
    if any(blank.get(k) for k in ("reviewer", "review_method", "reviewed_on")):
        raise ValueError("Refusing to rebind a completed review")
    blank["workbook_sha256"] = binary_sha256(book)
    template.write_text(json.dumps(blank, ensure_ascii=False, indent=2) + "\n")
    check(root, "scripts/build_pages.py")
    project_year1(data, manifest, regulation_ok)
    save(report, manifest)
    check(root, "data/validate.py", "--strict")
    pages = load(data / "pages.json")
    guide = load(data / "year1.json")
    scan(corpus, actual, pages + [{"text": json.dumps(guide, ensure_ascii=False)}], blocked, groups)
    return manifest


def scan(master, rows, pages, blocked, affected):
    """Scan all languages, titles, notes, metadata and exported production text."""
    patterns = {}
    for r in master.values():
        for c in claims(r):
            if c["claim_id"] not in blocked:
                continue
            value = c.get("value")
            if type(value) is int and value >= 100000 and c.get("unit", "").startswith("VND"):
                patterns[c["claim_id"]] = money(value)
            if isinstance(value, str) and "@" in value:
                import re

                patterns[c["claim_id"]] = re.compile(re.escape(value), re.IGNORECASE)
    for row in rows.values():
        if any(c["claim_id"] in blocked for c in claims(row)):
            raise ValueError("blocked claim retained")
        if row["group_id"] in affected and row["verification_status"] != "CONDITIONAL":
            raise ValueError("missing quarantine")
    for item in list(rows.values()) + pages:
        text = " ".join(
            str(item.get(k) or "") for k in ("title", "text", "question", "answer", "note")
        )
        for key, pattern in patterns.items():
            if pattern.search(text):
                raise ValueError("residual value: " + key)


def assess(root, manifest, previous):
    data = root / "data"
    scores = json.loads(check(root, "data/maintenance_check.py"))
    baseline = load(ROOT / "baseline.json")
    if scores["fixtures"] != baseline["fixtures"]:
        raise ValueError("evaluation fixtures changed")
    affected = set(manifest["quarantined_groups"])
    master = read_corpus(MASTER)[0]
    losses = {}
    for suite, misses in scores["misses"].items():
        new = set(misses) - set(baseline["misses"][suite])
        for case in read_cases(suite):
            if case["query_id"] in new:
                lost = sorted({master[g["doc_id"]]["group_id"] for g in case["gold"]} & affected)
                losses[case["query_id"]] = lost or ["ranking_change"]
    check(root, "data/evaluate_matrix.py")
    diagnostics = data / "eval/reports/failure_diagnostics.jsonl"
    failures = [
        {k: x[k] for k in ("suite", "case_id", "classification", "data_action")}
        for x in map(json.loads, diagnostics.read_text().splitlines())
    ]
    scope = load(data / "eval/reports/scope_checks_121_126.json")
    result = dict(
        scores=scores["suites"],
        pages=scores["pages"],
        fixtures=scores["fixtures"],
        losses=losses,
        failures=failures,
        scope_passed=scope["passed_count"],
        withheld=manifest["withheld_groups"],
        year1_withheld=manifest["year1"]["withheld"],
        year1_restored=sorted(set(previous.get("year1", {}).get("withheld", {}))
                              - set(manifest["year1"]["withheld"])),
        restored=sorted(
            set(previous.get("withheld_groups", {})) - set(manifest["withheld_groups"])
        ),
        fallback_groups=len(affected),
        leaks=0,
        checked_at=manifest["checked_at"],
        workbook_sha256=manifest["workbook_sha256"],
    )
    result["certification"] = "Separate release gates required. No reviewer attestation."
    result["failure_counts"] = dict(Counter(f["suite"] for f in failures))
    # Keep the independent release decision distinct from a successful data refresh.
    # A blocked certification returns 1. A crash or a missing report must still fail.
    check(root, "data/check_release.py", "--output", "gate.json", expected=(0, 1))
    gates = load(root / "gate.json")
    if gates["workbook_sha256"] != manifest["workbook_sha256"]:
        raise ValueError("Stale release report")
    result["gates"] = gates["gates"]
    result["release_status"] = gates["status"]
    save(data / "eval/reports/release.json", gates)
    for relative in ("decision_matrix_report.json", "scope_checks_121_126.json"):
        path = data / "eval/reports" / relative
        path.write_text(path.read_text(encoding="utf-8").replace(str(root) + "/", ""), encoding="utf-8")
    return result


def write_audit(root, documents, pins, manifest):
    """Record machine checks only. No reviewer fields or independent attestations."""
    data = root / "data"
    output = data / "eval/reports"
    rows, groups = read_corpus(data / "curated" / WORKBOOK.name)
    anchors = load(DATA / "eval/source_anchors.json")
    by_url = defaultdict(set)
    for row in rows.values():
        for url in [row["source"], row["secondary_source"], *(c["url"] for c in claims(row))]:
            if url:
                by_url[url].add(row["group_id"])
    sources = []
    for url, fp in pins["documents"].items():
        record = documents.get(url, {})
        text = record.get("text", "")
        required = list(anchors.get(url, []))
        if url in pins["monitor"]:
            required.append(pins["monitor"][url])
        checked = [a for a in required if normalized(a) in text]
        status = (
            "unavailable"
            if not text
            else (
                "accessible" if checked and len(checked) == len(required) else "locator_unmatched"
            )
        )
        sources.append(
            dict(
                url=url,
                groups=sorted(by_url[url]),
                state=status,
                checked_anchors=checked,
                http_status=200 if text else None,
                extraction=record.get("kind"),
                sha256=digest(text) if text else None,
                changed=bool(text and digest(text) != fp),
            )
        )
    save(
        output / "source_audit.json",
        dict(
            checked_at=manifest["checked_at"],
            workbook_sha256=manifest["workbook_sha256"],
            sources=sources,
            fingerprint_method="normalized document with rendered text and table OCR",
            source_anchors_sha256=canonical_text_sha256(DATA / "eval/source_anchors.json"),
        ),
    )
    # Preserve source review history in Git. The new ledger describes automated checks only.
    entries = []
    for gid, group in groups.items():
        row = group[0]
        ids = sorted(c["claim_id"] for c in claims(row))
        entries.append(
            dict(
                group_id=gid,
                risk=row["risk_level"],
                status="automated_comparison",
                source_checked_at=row["source_checked_at"],
                source_urls=sorted(url for url, gids in by_url.items() if gid in gids),
                source_locator=row["source_locator"],
                confirmed_claim_ids=ids,
            )
        )
    save(
        output / "source_review.json",
        dict(
            workbook_sha256=manifest["workbook_sha256"],
            method="Automated comparison of existing claim passages and metadata. No human attestation.",
            groups=entries,
        ),
    )


def run(apply=False, documents=None):
    pins = load(ROOT / "evidence.json")
    if pins["master"] != binary_sha256(MASTER) or pins["anchors"] != binary_sha256(
        DATA / "eval/source_anchors.json"
    ):
        raise ValueError("Evidence pins do not match master and source anchors")
    corpus, _ = read_corpus(MASTER)
    catalogue = inspect_catalogue(corpus, pins)
    last = ROOT / "current.json"
    previous = load(last) if last.exists() else {}
    guide_source = ROOT / "master/year1.json"
    if canonical_text_sha256(guide_source) != pins["year1"]:
        raise ValueError("Untracked Year 1 source edits")
    guide_target = DATA / "year1.json"
    original_guide = canonical_text_sha256(guide_target)
    if original_guide != previous["year1"]["guide_sha256"]:
        raise ValueError("Untracked Year 1 edits, refusing to overwrite")
    original = binary_sha256(WORKBOOK)
    if original != previous.get("workbook_sha256", load(ROOT / "baseline.json")["workbook"]):
        raise ValueError("Untracked workbook edits, refusing to overwrite")
    urls = {v["url"] for m in pins["claims"].values() for v in m.values()} | set(pins["tuition"])
    urls.update(r[k] for r in corpus.values() for k in ("source", "secondary_source") if r.get(k))
    if documents is None:
        documents = collect(urls)
    day = date.today()
    observations = observe(corpus, documents, load(DATA / "eval/source_anchors.json"))
    if observations.keys() != pins["claims"].keys():
        raise ValueError("claim index incomplete")
    state = evidence_state(observations, documents, pins)
    branch_dependencies(corpus, pins, documents, state)
    for key, entries in observations.items():
        if key not in state and all(v["reason"] for v in entries.values()):
            # The only non-occurrence substitute is the independently pinned tuition table.
            alternate = next(
                (
                    u
                    for u, fp in pins["tuition"].items()
                    if digest(documents.get(u, {}).get("text", "")) == fp
                ),
                None,
            )
            if key in ("cse_domestic_2026", "cse_international_2026") and alternate:
                entries["alternate"] = dict(
                    url=alternate, passage=pins["tuition"][alternate], reason=None
                )
            else:
                raise ValueError("missing evidence " + key)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        stage(root)
        url = load(guide_source)["regulation"]
        verified = digest(documents.get(url, {}).get("text", "")) == pins["documents"][url]
        manifest = build_candidate(root, corpus, state, day, observations, previous,
                                   regulation_ok=verified)
        write_audit(root, documents, pins, manifest)
        report = assess(root, manifest, previous)
        report["catalogue"] = catalogue
        report["sources"] = dict(Counter(d["kind"] for d in documents.values()))
        report["blocked"] = manifest["blocked"]
        report["source_status"] = [
            dict(
                url=url,
                kind=d["kind"],
                matches_snapshot=digest(d["text"]) == pins["documents"].get(url),
            )
            for url, d in documents.items()
        ]
        report["mode"] = "apply" if apply else "dry-run"
        report["data_status"] = (
            "issues"
            if (
                report["release_status"] != "passed"
                or report["year1_withheld"]
                or report["blocked"]
                or report["failures"]
                or report["losses"]
                or any(not s["matches_snapshot"] for s in report["source_status"])
            )
            else "clean"
        )
        if apply:
            if not manifest["quarantined_groups"] and report["losses"]:
                raise ValueError("Regression on supported public cases, candidate not applied")
            if binary_sha256(WORKBOOK) != original or day != date.today():
                raise ValueError("data or date changed during run")
            if pins["master"] != binary_sha256(MASTER) or pins != load(ROOT / "evidence.json"):
                raise ValueError("source inputs changed during maintenance")
            if (canonical_text_sha256(guide_source) != pins["year1"]
                    or canonical_text_sha256(guide_target) != original_guide):
                raise ValueError("Year 1 inputs changed during maintenance")
            inspect_catalogue(corpus, pins)
            if not any(d["text"] for d in documents.values()):
                raise ValueError("Total outage: no verified candidate")
            save(root / "data/maintenance/report.json", report)
            paths = [
                "eval/reports/source_review.json",
                "eval/reports/source_audit.json",
                "maintenance/report.json",
                "eval/reports/release.json",
                "eval/reports/coverage.json",
                "eval/reports/decision_matrix_report.json",
                "eval/reports/scope_checks_121_126.json",
                "eval/reports/failure_diagnostics.jsonl",
                "eval/claim_state.jsonl",
                "eval/holdout_review_template.json",
                "year1.json",
                "maintenance/current.json",
                "pages.json",
                "curated/" + WORKBOOK.name,
            ]
            replace_all([(root / "data" / p, DATA / p) for p in paths])
        return report


if __name__ == "__main__":
    import fcntl

    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        with MASTER.open("rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            report = run(args.apply)
            print(json.dumps(report, indent=2, ensure_ascii=False))
            sys.exit(2 if report["data_status"] == "issues" else 0)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}))
        sys.exit(1)
