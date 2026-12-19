# Unattended CSE data maintenance

## Setup and operation

Run from the repository root with Python 3.11 or later on macOS or Linux. Install the project dependencies and the data extras. OCR needs Poppler (`pdftoppm`) and Tesseract with English and Vietnamese language files on PATH. The maintenance command needs network access to the public sources. It uses the platform file lock and starts its own headless browser when needed.

```sh
python -m pip install -r requirements.txt -r data/requirements-source-audit.txt
python -m playwright install chromium
python -B data/maintain.py --dry-run
python -B data/maintain.py --apply
```

The last line is the complete refresh command. The preview is optional. Both modes emit JSON on stdout. A run takes several minutes when it needs OCR and browser rendering. Only apply mode writes the local dataset. No command schedules future runs, commits changes, deploys, restarts a server or contacts an LLM.

| Exit | Meaning | Automated handling |
|---|---|---|
| 0 | All checks passed | Keep the candidate and report. |
| 1 | Processing, validation, input integrity or publication failed | Reject the run. Retry once inputs and services are available. Treat the existing index as potentially stale. |
| 2 | Completed with withheld claims, changed sources, remaining evaluation failures or blocked certification | Keep the safe local projection in apply mode. Do not promote it to production. Continue subsequent refreshes. |

A total network outage prevents publication. The command leaves existing files in place in that case. A process that already loaded the previous index can still answer from it. The backend team owns reload, cache expiry, runtime abstention and model changes.

## Evidence and recovery

1. `maintenance/master/source.xlsx` preserves original wording and calculations outside the serving directory. Its hash and the exact source anchors are pinned in `maintenance/evidence.json`. Do not place backups, documentation or a second workbook in `curated/`. The existing builder ingests all such inputs.
2. The runner fetches only public records. It retries transient HTTP failures twice and tries rendering or OCR when supported. It checks published passages, changed document fingerprints, structured values, periods and selected table layouts. A changed or ambiguous claim is withheld unless equivalent evidence passes. The CSE admissions table requires its programme code, headers and expected cell values. A new table layout cannot supply a replacement value by guesswork.
3. The source inventory maps claims to groups. Additional checks find repeated money amounts, emails, long evidence phrases and calculation dependencies. The runner removes unsafe clauses in every translation. If safe separation has no tested rule, it replaces the affected answer and title with a localized notice and retains the official reference. It reports withheld groups separately. Exact matches cannot identify every unstructured paraphrase.
4. The runner builds a fresh candidate, checks its fields against the deterministic projection, then uses the unchanged page builder and evaluation code in a temporary copy. Source evidence offsets remain checked against the master. Scoring uses the actual candidate excerpts and keeps all original questions. Missing evidence still counts as missed. `maintenance/report.json` lists losses, recoveries and individual public failures.
5. Apply mode replaces validated files one at a time, with the workbook last. It restores earlier bytes on a caught write failure. This is not a database transaction. A machine crash between replacements can leave inconsistent hashes. Restore a matching set of data files from the same known revision in an isolated checkout and rerun the command with current sources before use. Never publish a backup directly. A mismatched hash blocks silent overwrites.
6. Every run begins again from the source workbook. Matching evidence automatically restores withheld facts and recalculates eligibility. A changed amount or new rule outside the pinned evidence remains quarantined. Introducing a genuinely new rule requires a versioned data change with supporting source anchors and tests. No periodic review queue is needed.

## Diagnostic commands

```sh
python -B scripts/build_pages.py
python -B data/validate.py --strict
python -B -m unittest discover -s data/tests
python -B data/evaluate.py --all
python -B data/evaluate_matrix.py
python -B data/check_release.py --output data/eval/reports/release.json
```

The release checker intentionally returns a nonzero exit code while any gate remains blocked. It does not provide proof of independent review. The optional process below is separate from the maintenance command and never runs as part of a refresh.

## Automated answer diagnostics

With a running local Ollama instance, run `python -B data/check_answer_scope.py --model gemma3:1b` from the repository root. This optional smoke test calls only the local model. It repeats eight public acceptance cases twice. A replay accepts a JSONL capture with `id`, `attempt`, `language`, `answer` and `sources` containing excerpts. The replay model label is caller-supplied. The [stored diagnostic](maintenance/answer_checks.json) gives warnings from the tested workbook. Compare its digest before using it with a newer release.

These checks look for missing amounts, absent evidence, incorrect citation indexes and scope errors. They can miss errors and flag legitimate comparisons. They do not produce independent grades. The data refresh runs without Ollama.

## Optional independent certification procedure

Run the capture against the local service serving a freshly built workbook. Verify the served index and supply the actual configured model ID. Keep captures and grading outside Git if they include data that should not be shared. Each manual grade is a JSON object with `case_id`, `attempt`, and boolean flags `correct`, `complete`, `scope_correct`, `behavior_correct`, and `critical_fabrication`. Include integer `citations_supported` and `citations_total`. Mark a claim with the wrong cohort, an invented critical value, or an unsupported private status as a critical failure. Review cited excerpts for support and use the supplied rubric for content and behavior. Review every attempt, including all three critical repetitions.

Aggregate with `python data/evaluate_answers.py --capture CAPTURE.json --grades GRADES.json`. To also compute end-to-end release status, supply the same capture and grades to `data/check_release.py`. The capture identifies the local workbook, fixture, and declared model. The server's status endpoint does not attest the deployed index hash, so verify deployment provenance independently.
