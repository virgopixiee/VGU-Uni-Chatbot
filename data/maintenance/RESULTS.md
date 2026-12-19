# VGU data maintenance results · 19 December 2026

**Local candidate applied. Production release blocked.** The command completed with exit 2. It required no manual decisions. It updated only data files and the disposable page index. Nothing was deployed.

## Evidence

[The source audit](../eval/reports/source_audit.json) found 22 HTML sources, 17 pages requiring browser rendering and 14 PDFs. All 53 matched the saved observations on the final refresh. Of 295 claims, 233 were marked supported and 62 retained known uncertainty. No claim was quarantined in this run. This measures continuity against stored records. It cannot independently prove every claim.

The source workbook keeps historical values, so later availability checks can restore an affected fact without reconstructing it from a fallback. [Evidence fingerprints](evidence.json) cover the source workbook, monitored documents and passages. [The serving workbook](../curated/knowledge_base_v4.xlsx) contains 188 groups, each in three languages. Production includes 376 English and Vietnamese pages.

## Comparison with 0d7799b

| Public diagnostic | Baseline | Candidate |
|---|---:|---:|
| Unit tests passing | 51/51 | 71/71 |
| Acceptance evidence among six results, each language | 20/20 | 20/20 |
| Development, English | 631/676 | 631/676 |
| Development, Vietnamese | 570/676 | 576/676 |
| Development, German | 165/208 | 165/208 |
| Main decision matrix failures | 29 | 26 |
| First supplemental round failures | 6 | 3 |
| Second supplemental round failures | 3 | 3 |
| First-year scope checks passing | 4/6 | 6/6 |

The [baseline](baseline.json) and [current report](report.json) use the same public query sets. No previously complete evaluation, acceptance or development item lost its required evidence in the top six. Scope case 124 now checks for an actual warning about missing materials and exemption. It previously failed unconditionally. That improvement includes an evaluation correction.

## Failure drills

The offline tests include a missing translation, an expired active record, preserved historical scope, an unreadable source, disagreement between tuition tables, incomplete OCR, a failed file replacement and later recovery. Removing the 2026 domestic rate also withheld dependent estimates, while the 2025 rate stayed available. The contact test caught an email repeated outside its declared groups. The resulting scan covers repeated emails, major money amounts and long exact evidence phrases. It cannot detect every paraphrase.

An additional simulation removed each of the 53 sources in turn and checked projected rows for quality and residual values. Selected outages also ran through the production builder. The full outage test generated only conditional notices in isolation. The apply command rejects a total outage and leaves the existing local files in place.

## Remaining issues

The [diagnostic list](../eval/reports/failure_diagnostics.jsonl) contains 25 competing results, four retrieval misses and three evidence gaps. The latter concern current sports facility access and pricing, health office hours and fees, and CSE-specific mentoring or buddy registration. Related pages do not settle all requested details. Do not infer eligibility or a current schedule from a related service description.

The [local model diagnostic](answer_checks.json) covers eight public prompts run twice using Gemma 3 1B. The served index was identical across the capture and final refresh. Seven attempts triggered one or more warnings. Three of the four future tuition replies applied older fees to 2027. These warnings are limited checks of the sample. They do not measure deployed accuracy or satisfy independent grading.

The [release report](../eval/reports/release.json) passes structure, factual integrity, source freshness and coverage. Retrieval, generated answers and independent assurance remain blocked. The independent holdout is unmeasured. Future system work includes handling unsupported years before generation, checking amounts against the requested period, rejecting unsupported guarantees and expiring cached pages. These changes belong outside the data directory.
