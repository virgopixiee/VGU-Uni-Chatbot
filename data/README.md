# VGU CSE knowledge base

The production loader reads [knowledge_base_v4.xlsx](curated/knowledge_base_v4.xlsx), sheet `Sheet1`. The workbook contains 188 knowledge groups with one Vietnamese, English, and German row per group (564 rows total). Production indexes English and Vietnamese. German is evaluated offline. Keep benchmarks and reports outside `curated/`. The generated `data/pages.json` is a disposable index.

## Automated maintenance

Run `python -B data/maintain.py --dry-run` to preview or `python -B data/maintain.py --apply` to refresh the local candidate. No input or grading is required. Exit 2 means the run finished with unresolved issues. An applied candidate can still be blocked for release. See the [runbook](MAINTENANCE.md) and [latest data report](maintenance/report.json).

## Individual diagnostics

Run from the repository root.

```bash
python data/validate.py
python -m unittest discover -s data/tests
python data/evaluate.py --all
python scripts/build_pages.py
python data/check_release.py --output data/eval/reports/release.json
```

The regular validator checks the file and fixtures and prints a review queue. `--strict` fails if that queue is nonempty. The release command checks the actual production loader and ranker, runs 20 seeded page-order permutations, and fails unmet release gates. The current release is blocked.

Use `python data/audit_sources.py --output /tmp/vgu-sources.json` to check URLs. Use `--previous` to compare fingerprints. That legacy probe uses a different fingerprint scheme. The maintenance command also handles browser rendering and OCR. Use `python data/evaluate_answers.py --url http://localhost:8000 --model MODEL --output /tmp/vgu-answers.json` when the actual chatbot is available.

See [the data card](DATA_CARD.md), [maintenance instructions](MAINTENANCE.md), [change log](CHANGELOG.md), and [release report](eval/reports/release.json).

## Where to find evidence

- [Maintenance results](maintenance/RESULTS.md) summarize the dated run and remaining gaps. [Current state](maintenance/current.json) identifies the serving workbook. Compare digests before using a report.
- [Evaluation history](eval/reports/benchmark_changes.md) records fixture changes. [Clean snapshot](eval/reports/baseline_snapshot.json) measures build parity. The [maintenance baseline](maintenance/baseline.json) is the fixed regression reference.
- The [question bank](research/question-bank.csv), [first-year probes](research/first-year.csv) and [scope checks](research/scope-checks.csv) feed the decision matrix. Historical ranking columns in the bank describe the original experiment.
- [Exploratory results](exploratory-results/README.md) have a separate publication directory. Run logs never supply facts to the serving workbook.
