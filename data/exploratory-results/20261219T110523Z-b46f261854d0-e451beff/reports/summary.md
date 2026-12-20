# VGU-Uni-Chatbot Exploratory Evaluation Report — `20261219T110523Z-b46f261854d0-e451beff`

## Partial / Early-Stop Notice
- **Completion Status:** partial (incomplete)
- **Early-Stop Reason:** user requested early stop due to local hardware throughput of ~123-175 turns/hour on 4 GB VRAM / 7.8 GB RAM
- **Missing Outputs:** `Phase broad: 4331/5000 turns unexecuted (669/5000 completed)`, `Phase variations: 1500/1500 turns unexecuted (0/1500 completed)`, `Phase conversation: 1800/1800 turns unexecuted (0/1800 completed)`, `Phase consistency: 2500/2500 turns unexecuted (0/2500 completed)`, `Phase 5 (adaptive): 0/1000 turns generated/executed (manifest adaptive freeze not reached)`, `Phase german: 200/200 turns unexecuted (0/200 completed)`
- **Unexecuted / Remaining Phases:**

| Phase | Planned | Completed | Remaining |
|---|---:|---:|---:|
| broad | 5000 | 669 | 4331 |
| variations | 1500 | 0 | 1500 |
| conversation | 1800 | 0 | 1800 |
| consistency | 2500 | 0 | 2500 |
| adaptive | 1000 | 0 | 1000 |
| german | 200 | 0 | 200 |

## Run Metadata & Integrity
- **Run ID:** `20261219T110523Z-b46f261854d0-e451beff`
- **Tested `main` SHA:** `b46f261854d0b9db7f9f14b791e2bd6d4fa26df3`
- **Reference `codex/data` SHA:** `0c41f007d64963d63f35fc1023a348ab259c5436`
- **Model:** `gemma3:4b` (local Ollama)
- **Latency Threshold (`P01`):** `30000 ms`
- **Scoring Version:** `1.0.0`
- **Reconciliation Status:** `ISSUES_DETECTED`

## Overall Campaign & Supported-Language (`en`/`vi`) KPIs
- **Total Planned Turns (manifest):** 11000
- **Valid HTTP 200 Interactions:** 665
- **Terminal Execution Errors:** 4
- **Supported (`en`/`vi`) Valid Turns:** 665 *(excludes Phase 6 German exploratory)*
- **Supported (`en`/`vi`) PASS Rate:** 3.31% (22 PASS)
- **Supported (`en`/`vi`) PASS + EXPECTED_ABSTENTION Rate:** 5.86%
- **Supported (`en`/`vi`) PARTIAL / FAIL / UNVERIFIED:** 182 / 444 / 0
- **Supported (`en`/`vi`) Latency p50 / p95 / max (ms):** 21204.97 / 70527.16 / 111562.05

## Per-Phase Breakdown
| Phase | Planned | Valid HTTP | Errors | PASS | PARTIAL | FAIL | EXPECTED_ABSTENTION | UNVERIFIED | PASS Rate | p50 ms | p95 ms | Scope |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| broad | 5000 | 665 | 4 | 22 | 182 | 444 | 17 | 0 | 3.31% | 21204.97 | 70527.16 | Supported (EN/VI) |
| variations | 1500 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A | Supported (EN/VI) |
| conversation | 1800 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A | Supported (EN/VI) |
| consistency | 2500 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A | Supported (EN/VI) |
| german | 200 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | N/A | N/A | N/A | Exploratory (excluded from EN/VI rates) |

## Phase 6 German Exploratory Language Section (Segregated)
- *Note: Phase 6 German turns are graded against paired workbook `de`/`en`/`vi` `group_id` evidence and explicitly excluded from supported `en`/`vi` rates.*
- **Planned / Valid HTTP:** 200 / 0
- **German PASS / PARTIAL / FAIL / EXPECTED_ABSTENTION / UNVERIFIED:** 0 / 0 / 0 / 0 / 0
- **German PASS Rate:** N/A

## Paired & Consistency Metrics
- **Phase 2 Variations (3x meaning-preserving):** 0/0 families consistent (N/A)
- **Phase 3 Multi-Turn vs Control:** 0/0 pairs retained context (N/A); 0 context-loss drops (`C01`)
- **Phase 4 Consistency (5x fresh sessions):** 0/0 families stable (N/A)
- **Phase 6 German vs Paired Broad:** 0/0 both passed; 0 Broad-only passes

## Top Ranked Failure Clusters
| Rank | Cluster ID | Code | Stage | Topic | Families | Cases | Priority | Fix Stage |
|---:|---|---|---|---|---:|---:|---:|---|
| 1 | `9ba7ad8e7d17a858` | `G06` | `grounding` | `unknown_out_of_scope` | 10 | 10 | 180.00 | Improve negation/eligibility verification and refusal calibration |
| 2 | `6415410c21bb547a` | `G06` | `grounding` | `unknown_out_of_scope` | 6 | 6 | 108.00 | Improve negation/eligibility verification and refusal calibration |
| 3 | `ebf89a3f711c05fa` | `G06` | `grounding` | `unknown_out_of_scope` | 4 | 4 | 72.00 | Improve negation/eligibility verification and refusal calibration |
| 4 | `2df56f70b249b36d` | `G03` | `grounding` | `unknown_out_of_scope` | 7 | 7 | 63.00 | Validate and repair [n] citation indices and URLs post-generation |
| 5 | `d227ad7041665ddf` | `G06` | `grounding` | `language_requirements` | 3 | 3 | 54.00 | Improve negation/eligibility verification and refusal calibration |
| 6 | `3c2de29a368302fe` | `G06` | `grounding` | `transport_navigation` | 3 | 3 | 54.00 | Improve negation/eligibility verification and refusal calibration |
| 7 | `7aeaaa94b37c0716` | `G03` | `grounding` | `unknown_out_of_scope` | 5 | 5 | 45.00 | Validate and repair [n] citation indices and URLs post-generation |
| 8 | `375107c1c9b75624` | `G06` | `grounding` | `administration` | 2 | 2 | 36.00 | Improve negation/eligibility verification and refusal calibration |
| 9 | `bb64cbbaa9fe5d1c` | `G06` | `grounding` | `admissions_enrollment` | 2 | 2 | 36.00 | Improve negation/eligibility verification and refusal calibration |
| 10 | `b6983eab5d6ac432` | `G06` | `grounding` | `admissions_enrollment` | 2 | 2 | 36.00 | Improve negation/eligibility verification and refusal calibration |
| 11 | `c75bf1b1cdee464e` | `G06` | `grounding` | `admissions_enrollment` | 2 | 2 | 36.00 | Improve negation/eligibility verification and refusal calibration |
| 12 | `caed1a1af2e516af` | `G06` | `grounding` | `campus_services` | 2 | 2 | 36.00 | Improve negation/eligibility verification and refusal calibration |
| 13 | `7bf0709c653ed643` | `G06` | `grounding` | `curriculum` | 2 | 2 | 36.00 | Improve negation/eligibility verification and refusal calibration |
| 14 | `9a803fd2b45c6673` | `G06` | `grounding` | `curriculum` | 2 | 2 | 36.00 | Improve negation/eligibility verification and refusal calibration |
| 15 | `7743e044f1a7fdef` | `G06` | `grounding` | `exchange` | 2 | 2 | 36.00 | Improve negation/eligibility verification and refusal calibration |

## Reproducible Commands (Sanitized `<HARNESS_ROOT>`)
```text
cd <HARNESS_ROOT>
./run-all status --run-id 20261219T110523Z-b46f261854d0-e451beff
./run-all resume --run-id 20261219T110523Z-b46f261854d0-e451beff
./run-all report --run-id 20261219T110523Z-b46f261854d0-e451beff
./run-all replay --run-id 20261219T110523Z-b46f261854d0-e451beff --target-ref b46f261854d0b9db7f9f14b791e2bd6d4fa26df3
```
