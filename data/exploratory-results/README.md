# Exploratory chatbot runs

Publish each finished campaign in a new directory named with its UTC start time and tested main commit. Use a separate checkout of the latest codex/data for publication. Stage only that run directory, inspect the staged paths and push without force. Verify the remote commit and checksums. Preserve previous runs. A partial run must be clearly marked incomplete.

- Include a machine-readable manifest with run ID, tested main SHA, UTC dates, model and digest, workbook and rebuilt index hashes, server page counts by language, completion status, planned and actual counts, retry policy and scoring version.
- Keep redacted questions, answers, ordered excerpts, assessments, failures and errors as compressed JSONL with joinable case and attempt IDs. Use numbered chunks for large outputs. Include the replay inputs, analysis, readable summary, metrics and offline dashboard. List each published file except the checksum list itself in `checksums.sha256`, relative to the run directory.
- Use synthetic identities. Omit credentials, personal data, absolute local paths, unredacted traces, model weights, environments, caches and executable runners. Keep temporary files and raw captures outside Git. Validate redaction and escape untrusted text for HTML and spreadsheet exports.
- Store no results in `curated/`. The page builder reads that directory and the maintenance runner excludes exploratory results from staging. Campaign observations cannot automatically change a workbook, source record, expected answer or release decision.

The tested commit can differ from the branch receiving the results. Report that distinction and compare only runs with documented inputs.
