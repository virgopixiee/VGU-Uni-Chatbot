# VGU CSE knowledge base

The production loader reads [knowledge_base_v4.xlsx](curated/knowledge_base_v4.xlsx), sheet `Sheet1`. The workbook contains 181 knowledge groups with one Vietnamese, English, and German row per group (543 rows total). Production indexes English and Vietnamese. German is evaluated offline. Keep benchmarks and reports outside `curated/`. The generated `data/pages.json` is a disposable index.

Run from the repository root.

```bash
python data/validate.py
python -m unittest discover -s data/tests
python data/evaluate.py --all
python scripts/build_pages.py
python data/check_release.py --output data/eval/reports/release.json
```

The regular validator checks the file and fixtures and prints a review queue. `--strict` fails if that queue is nonempty. The release command checks the actual production loader and ranker, runs 20 seeded page-order permutations, and fails unmet release gates. The current release is blocked.

Use `python data/audit_sources.py --output /tmp/vgu-sources.json` to check URLs. Use `--previous` to compare fingerprints. Rendered pages and PDFs still require inspection. Use `python data/evaluate_answers.py --url http://localhost:8000 --model MODEL --output /tmp/vgu-answers.json` when the actual chatbot is available.

See [the data card](DATA_CARD.md), [maintenance instructions](MAINTENANCE.md), [change log](CHANGELOG.md), and [release report](eval/reports/release.json).
