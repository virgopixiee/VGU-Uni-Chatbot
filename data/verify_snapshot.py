"""Clean-snapshot build verification and baseline digest logger."""

import argparse
from contextlib import redirect_stdout
from datetime import date
import gc
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile

from openpyxl import load_workbook

DATA_DIR = Path(__file__).resolve().parent
REPO_ROOT = DATA_DIR.parent
for _path in (str(REPO_ROOT), str(DATA_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from backend.config import load_settings
from backend.pages import deserialize_pages
import run_live_eval
from scripts import build_pages
from validate import (
    LANGUAGES,
    WORKBOOK,
    binary_sha256,
    canonical_text_sha256,
    read_corpus,
    require,
    write_text_lf,
)

EXPECTED_COLUMNS = (
    "id",
    "category",
    "language",
    "question",
    "answer",
    "source",
    "year",
    "note",
    "group_id",
    "record_type",
    "verification_status",
    "secondary_source",
    "last_verified",
    "status",
    "last_reviewed",
    "review_evidence",
    "applicable_scope",
    "intent",
    "risk_level",
    "scope_type",
    "valid_from",
    "valid_until",
    "review_due",
    "source_title",
    "source_locator",
    "source_checked_at",
    "claim_evidence",
    "related_groups",
    "calculation",
)
BASELINE_FIXTURES = (
    "eval",
    "acceptance",
    "development",
    "cross_year_live_audit",
    "holdout_internal_v2",
)
DEFAULT_OUT = DATA_DIR / "eval" / "reports" / "baseline_snapshot.json"


def verify_clean_snapshot(output_path: Path | None = None) -> dict:
    """Build pages in a clean temp dir from a copy of knowledge_base_v4.xlsx and log digests."""
    supported = {".xlsx", ".csv", ".md", ".txt"}
    curated_files = [
        p
        for p in WORKBOOK.parent.rglob("*")
        if p.is_file() and p.suffix.lower() in supported and not p.name.startswith("~$")
    ]
    require(curated_files == [WORKBOOK], f"Expected sole workbook {WORKBOOK}, found {curated_files}")

    wb = load_workbook(WORKBOOK, read_only=True)
    try:
        require(wb.sheetnames == ["Sheet1"], f"Expected sole sheet Sheet1, found {wb.sheetnames}")
        header = tuple(cell.value for cell in next(wb["Sheet1"].iter_rows(max_row=1)))
        require(header == EXPECTED_COLUMNS, f"Workbook columns mismatch: {header}")
    finally:
        wb.close()

    corpus, groups = read_corpus()
    group_count = len(groups)
    row_count = len(corpus)
    require(row_count == group_count * len(LANGUAGES), "Incomplete trilingual groups")
    expected_en_vi_pages = sum(1 for row in corpus.values() if row["language"] in {"en", "vi"})
    require(expected_en_vi_pages == group_count * 2, "Expected 2 EN+VI pages per group")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        temp_curated = tmp / "curated"
        temp_curated.mkdir(parents=True, exist_ok=True)
        temp_wb = temp_curated / WORKBOOK.name
        shutil.copy2(WORKBOOK, temp_wb)
        temp_pages_out = tmp / "pages.json"

        orig_curated = build_pages.CURATED_DIR
        orig_primary = build_pages.PRIMARY_OUT
        build_pages.CURATED_DIR = temp_curated
        build_pages.PRIMARY_OUT = temp_pages_out
        try:
            with redirect_stdout(io.StringIO()):
                build_pages.build_primary()
        finally:
            build_pages.CURATED_DIR = orig_curated
            build_pages.PRIMARY_OUT = orig_primary
            gc.collect()

        require(temp_pages_out.exists(), "Clean-snapshot build did not produce temp pages.json")
        temp_items = json.loads(temp_pages_out.read_text(encoding="utf-8"))
        temp_pages = deserialize_pages(temp_items)
        require(
            len(temp_pages) == len(temp_items) == expected_en_vi_pages,
            f"Expected {expected_en_vi_pages} serialized pages, got {len(temp_pages)}",
        )
        temp_canonical = canonical_text_sha256(temp_pages_out)

        settings = load_settings()
        working_pages = Path(settings.data_file)
        if not working_pages.is_absolute():
            working_pages = REPO_ROOT / working_pages

        if working_pages.exists():
            working_items = json.loads(working_pages.read_text(encoding="utf-8"))
            working_deserialized = deserialize_pages(working_items)
            require(
                working_deserialized == temp_pages,
                "Deserialized page parity mismatch against working-tree data/pages.json",
            )
            working_canonical = canonical_text_sha256(working_pages)
            require(
                working_canonical == temp_canonical,
                "Canonical UTF-8 LF digest mismatch against working-tree data/pages.json",
            )
            pages_binary_hash = binary_sha256(working_pages)
            pages_canonical_hash = working_canonical
        else:
            pages_binary_hash = binary_sha256(temp_pages_out)
            pages_canonical_hash = temp_canonical

    fixture_hashes = {}
    for name in BASELINE_FIXTURES:
        p = DATA_DIR / "eval" / f"{name}.jsonl"
        require(p.exists(), f"Missing baseline fixture {p}")
        fixture_hashes[name] = {
            "binary_sha256": binary_sha256(p),
            "canonical_sha256": canonical_text_sha256(p),
        }
    holdout_path = DATA_DIR / "eval" / "holdout.jsonl"
    if holdout_path.exists():
        fixture_hashes["holdout"] = {
            "binary_sha256": binary_sha256(holdout_path),
            "canonical_sha256": canonical_text_sha256(holdout_path),
        }

    anchors_path = DATA_DIR / "eval" / "source_anchors.json"
    require(anchors_path.exists(), f"Missing {anchors_path}")
    anchors_binary = binary_sha256(anchors_path)
    anchors_canonical = canonical_text_sha256(anchors_path)

    detection = run_live_eval.detect_llm()
    configured_model = {
        "provider": settings.provider,
        "model": settings.ollama_model if settings.provider == "ollama" else settings.gemini_model,
        "ollama_url": settings.ollama_url,
        "data_file": settings.data_file,
    }
    live_model_status = "available" if detection.get("available") else "unavailable"

    snapshot = {
        "recorded_at": date.today().isoformat(),
        "workbook_sha256": binary_sha256(WORKBOOK),
        "pages_json_sha256": pages_binary_hash,
        "pages_json_canonical_sha256": pages_canonical_hash,
        "fixture_hashes": fixture_hashes,
        "source_anchors_sha256": anchors_binary,
        "source_anchors_canonical_sha256": anchors_canonical,
        "canonical_source_anchors_sha256": anchors_canonical,
        "index_page_count": expected_en_vi_pages,
        "group_count": group_count,
        "row_count": row_count,
        "columns": list(EXPECTED_COLUMNS),
        "snapshot_parity_ok": True,
        "configured_model": configured_model,
        "live_model_status": live_model_status,
        "live_model_reason": detection.get("reason"),
    }

    if output_path is not None:
        write_text_lf(output_path, json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n")
    return snapshot


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    snapshot = verify_clean_snapshot(args.output)
    print(
        f"Verified clean snapshot: {snapshot['group_count']} groups, "
        f"{snapshot['row_count']} rows, {snapshot['index_page_count']} pages; "
        f"model={snapshot['configured_model']['provider']}/{snapshot['configured_model']['model']} "
        f"({snapshot['live_model_status']})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
