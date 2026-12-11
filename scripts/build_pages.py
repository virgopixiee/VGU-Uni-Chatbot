import csv
import json
from collections import Counter
from tempfile import NamedTemporaryFile
from pathlib import Path

CURATED_DIR = Path("data/curated")
PRIMARY_OUT = Path("data/pages.json")

# Languages to load from the spreadsheet. The bot answers in the language of the
# question, so every language listed here is searched.
LANGS = ("en", "vi")
REQUIRED_COLUMNS = ["id", "category", "language", "question", "answer", "source"]


def _cell_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))  # 2026.0 -> 2026
    return str(value).strip()


def read_rows(path: Path) -> list[dict[str, str]]:
    """Read a CSV or XLSX file into a list of {column: text} dicts."""
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            return [
                {(k or "").strip(): (v or "").strip() for k, v in row.items()}
                for row in csv.DictReader(f)
            ]
    from openpyxl import load_workbook

    ws = load_workbook(path, read_only=True, data_only=True).worksheets[0]
    rows = ws.iter_rows(values_only=True)
    header = [str(c).strip() if c is not None else "" for c in next(rows, [])]
    result = []
    for values in rows:
        if not any(v is not None and str(v).strip() for v in values):
            continue
        result.append(
            {
                header[i]: _cell_text(v)
                for i, v in enumerate(values)
                if i < len(header) and header[i]
            }
        )
    return result


def sheet_pages() -> list[dict]:
    workbook = CURATED_DIR / "knowledge_base_v4.xlsx"
    if not workbook.is_file():
        raise SystemExit(f"Missing pilot workbook: {workbook}")
    rows = read_rows(workbook)
    required = {*REQUIRED_COLUMNS, "record_type", "verification_status", "group_id"}
    if not rows or required.difference(rows[0]):
        raise SystemExit("The pilot workbook is empty or missing v4 columns.")
    pages = []
    ids = set()
    counts = Counter()
    for row in rows:
        lang, kind = row["language"], row["record_type"]
        if lang not in LANGS or kind not in {"kb_faq", "corpus_section"}:
            continue
        if row["verification_status"] != "VERIFIED":
            continue
        if any(not row[k] for k in required) or row["id"] in ids:
            raise SystemExit(f"Invalid or duplicate knowledge record: {row['id']}")
        ids.add(row["id"])
        counts[lang, kind] += 1
        pages.append(dict(url=row["source"], title=row["question"],
                          text=row["answer"], lang=lang, group=row["group_id"]))
    if not pages:
        raise SystemExit("No verified pilot records found.")
    for (lang, kind), count in sorted(counts.items()):
        print(f"{lang} {kind}: {count}")
    return pages


def build_primary() -> None:
    pages = sheet_pages()
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=PRIMARY_OUT.parent,
                            delete=False) as output:
        json.dump(pages, output, ensure_ascii=False, indent=2)
    Path(output.name).replace(PRIMARY_OUT)
    print(f"Indexed {len(pages)} records from v4.")


if __name__ == "__main__":
    build_primary()
