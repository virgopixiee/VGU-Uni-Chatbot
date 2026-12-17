# CSE data improvement plan | No scheduled human review

## Execution instructions for the attached plan

Work in [VGU-Uni-Chatbot](https://github.com/virgopixiee/VGU-Uni-Chatbot/tree/codex/data) on **codex/data**. The user wants implementation, tests, a commit and a push. This file is the only attachment needed. The repository contains all supporting files.

1. Inspect Git status and verify origin. Preserve local work. Fetch origin, switch to codex/data (create a tracking branch from origin/codex/data if absent), then pull with fast-forward only. If existing work conflicts, use a clean checkout of the remote branch. Never reset someone else's work. Read the latest data/research/PLAN.md and FINDINGS.md after pulling. Resolve the relative links here from data/research/.
2. Implement all increments below, starting with the baseline and first-year subjects. Only change data/. Preserve the original experimental evidence. No private folders, previous chat, ZIP or student credentials are needed. If a source is unavailable, record the gap and keep working on supported items.
3. Test from the repository root in an isolated environment with requirements.txt, data/requirements-source-audit.txt and pytest. Run the checks below and in data/README.md. Keep machine-specific logs and temporary indexes out of commits. Distinguish unavailable live tests and existing blocked gates from new regressions. Do not claim certification based on automated checks.
4. Inspect the diff, stage all intended data changes and verify every staged path is under data/. Commit the implementation and evidence. Fetch origin again, integrate concurrent changes without overwriting them and rerun affected tests. Push normally with `git push origin HEAD:refs/heads/codex/data`. Never force-push. Verify the published SHA with `git ls-remote origin refs/heads/codex/data`. Report the SHA, changed files, tests, remaining gaps and gate status. A push shares the implementation and does not authorize deployment.

**First-year scope.** The student explicitly confirmed there are additional first-year subjects. Academic English, German, Introduction to Programming, Exploring Computer Science and Applied Math are examples from the materials available so far. They do not define the full year, a mandatory set or a fixed order.

**Recommendation** make the next increment about real first-year classes and the decisions families must make. Start with a small evidence-backed batch. Keep uncertain facts out of definitive answers. Stop expanding when the defined decisions are covered and automatic checks stop exposing new high-impact gaps.

This is a proposal following [the investigation and 120 live trials](FINDINGS.md). All implementation paths below are under data/. No serving records have been changed. The [original 100 questions](question-bank.csv), [20 additional first-year probes](first-year.csv) and [181-group inventory](group-inventory.csv) are ready to use. This supersedes no existing release rule.

## 1. Define what “correct” means

Use three separate outcomes for every claim.

1. **Supported for this scope.** The cited evidence establishes the specific fact, audience, date, unit and conditions given in the answer.
2. **Known uncertainty.** Credible sources disagree, the practice varies by class, or only historical data is available. State the limitation first and give the next source or office. Include historical values only when the question actually concerns that period.
3. **Unknown or unavailable.** Do not manufacture a price, seat, deadline, exam question or user-specific determination. Record what would be required to answer it. Where useful, provide a verified general route. Do not generate filler rows for every unsupported question.

An official page can prove what was published. A classroom artifact can establish what happened in a class. A registration rule needs a governing document for the applicable cohort. There is no universal “best” source across these decisions. This follows the [UK Government data-quality issues framework](https://www.gov.uk/government/publications/implement-a-data-quality-action-plan/data-quality-issues-framework) approach to prioritizing by impact. It also avoids wasting scarce effort rechecking every translation as though it were a new independent fact.

**No-review constraint.** No scheduled reading of rows, student surveys, manual relabeling or approval queue is assumed. Automation can identify stale evidence, compare claims and withhold unsupported changes. It cannot observe an unpublished practice change or independently certify accuracy. When no trustworthy resolution exists, remove the unsupported specific claim from the proposed release, retain the audit trail and flag the release if it would still mislead. Never auto-renew an inspection date just because a URL responded.

## 2. Establish the correct baseline first

- Main 4132ae0 loads knowledge_base.xlsx with 513 rows and 342 pages. This checkout f9649d7 contains knowledge_base_v4.xlsx with 543 rows and 362 pages. Code outside data/ is identical. A new result here does not update main. Preserve the V4 additions when preparing a data-only change for main.
- Build each candidate from a clean snapshot in temporary storage. Assert exactly one serving workbook, one Sheet1, all 29 columns, stable row/group IDs, complete EN/VI/DE groups and two production pages per group. Never place both workbook versions in curated/. The loader can skip duplicate IDs from the second file.
- Compare serialized pages to the build output, including language, title, URL and text, rather than trusting the row count. Log workbook, fixture, index and model digests next to every run. A different model or stale index is a different result.
- Use the existing validator, evaluator, source audit and release checker. Keep development results under data/eval/reports/ and run scripts that rewrite reports in a disposable copy. Canonicalize fixture text to UTF-8 LF inside data tooling, migrate digest producers and consumers together, and retain raw binary hashes. The previous audit reproduced a freshness failure from line endings alone.

## 3. Automate evidence maintenance without routinely reading rows

### A. Extract once per source, compare once per claim

Extend audit_sources.py and quality.py with a proposed eval/claim_state.jsonl outside curated/. Keep the serving schema intact. Each record should identify a stable claim key, dependent group IDs, language, subject, value, unit, intake or term, method, round, effective period, exception, evidence type, URL, section, supporting text fingerprint, observed date, next check and resolution. Reuse claim_evidence and existing source locators. Do not copy private documents into the repository.

For example, associate the domestic 2026 per-semester amount with 057, 060, 061, 145 and comparisons in 157. Store the one-semester price once in the comparison layer. Derive the two- and eight-semester figures by explicitly checked multiplication. Verify the intake, currency and exclusions on every dependent row. If the base amount becomes uncertain, block dependent estimates too.

Run a daily local or scheduled data job when available. Otherwise run the same command before each build. Use a fresh audit inside the current seven-day report window. Reuse the existing 7/30/60/90/180-day topic schedule in [maintenance guidance](../MAINTENANCE.md). A changed notice or expired deadline triggers an immediate check regardless of cadence.

| Signal | Automatic action | What is permitted to ship |
|---|---|---|
| Same section, scope and effective dates still valid | Save machine observation separately from substantive review | Existing supported wording within its validity window |
| Navigation changes only | Compare normalized evidence section, preserve original hash and locator | Same claim if relevant context is intact |
| Number, unit, date, exception, negation or cohort changed | Re-extract complete table row with headers and footnotes, compare dependent claims | Stage new value only when the exact scope and controlling source agree. Otherwise withhold it |
| Newer official notice | Check audience, issuing office, applicability and explicit supersession | Replace only overlapping claims. Keep historical records clearly dated |
| PDF scan, JavaScript page, missing anchor or unreachable URL | Try text layer, rendered section or OCR in temporary storage, retry boundedly. Record failure | No automatic approval of uncertain OCR, old manual checks or missing sections |
| Conflicting policies or student evidence | Preserve sources separately, classify disagreement, remove unqualified assertion | A scoped caveat or verified contact route |
| No evidence or sensitive personal question | Keep it in evaluation as a negative case | No new factual assertion |

**First deadline.** Fourteen existing manual source records expire on December 29–30, 2026. Their checks reference 29 distinct groups, 27 critical. The [inventory](group-inventory.csv) identifies them. An expiry invalidates that evidence path, not necessarily every fact in the group. Check alternative exact sources first. If none passes, mark gated claims unavailable in the candidate and leave the current release gate blocked. The existing 150 VERIFIED, 28 CONDITIONAL and 3 ESTIMATED English entries are labels, not a guarantee of current practice.

### B. Resolve source conflicts by question type

- For formal rights, fees and eligibility, use a signed decision or binding notice specific to the cohort, then official implementation instructions from the responsible office. A newer generic marketing page does not supersede a regulation.
- For what a course teaches, prefer a dated course outline or named module description. A current lecture deck can corroborate an example for that class. A textbook alone cannot establish which chapters were assigned. A student's account is a signal for investigation, never a universal requirement.
- For operational questions, prioritize a dated local notice for that week over an evergreen FAQ. If hours disagree, lead with uncertainty, give both published schedules only if useful, and point to the current notice. Do not average hours or favor the most repeated claim.
- For multilingual differences, compare normalized amounts, inequalities, units, negations, proper names, year, entity and exceptions. EN/VI/DE translations of one page count as one source. A translation-only conflict blocks the affected claim until deterministic evidence resolves it.
- Keep local observations out of public evidence URLs. Store only the minimum abstracted fact and whether the cohort is known. Never distribute copyrighted slides, textbooks, class rosters, student identifiers, answers or local file paths. The current validator restricts evidence domains. Preserve that protection.

## 4. First content batch

Use existing IDs for the same intent. Allocate new stable IDs only after a collision check. The five trial records were probes. Do not import them directly.

| Priority and groups | Proposed change | Required behavior |
|---|---|---|
| P0 · 007, 033, 034, 141, 148 | Separate the Foundation Year overview, later specialization examples and language preparation. Replace the implication that all students start with C/C++. | 57, 58, 73 give named non-language examples without moving thesis or internship into year one |
| P0 · 036, 107 and Academic Writing 2 | Expand the general writing answer with evidence-based writing, research and citation training where the official FY source supports them. Distinguish library support from assessment. Add a separate group if one answer cannot cover both intents. | 101–108 should answer supported skills without imposing one assignment, APA edition, tool, source count or deadline on everyone |
| P0 · new Introduction to Programming and Exploring CS groups | Include official names, Vietnamese equivalents, 60SCI025/026 and evidence-specific examples. Give one differentiating sentence about the other module. | 63–68 and 74 distinguish coding with Python from a CS survey. No invented hours, sequence or exemptions |
| P0 · 008 plus Applied Math candidate | Retain later mathematics. Separate probability in the public FY material from the local course title. Hold the chapter list out of the public workbook until a valid source binds it to the named course. | 59–62 and 75 respect the distinction between a book, a class and an exam |
| P0 · 034, 038–040, 051, 055 | Distinguish A1.1 starting level, admission, English placement, internal FY progress and degree credit. Put each conclusion before the qualifying numbers. | 13–14, 54, 69–72 never infer entry prerequisites or credit from unrelated rules |
| P0 · 057–061, 145, 157–158 | Keep yearly, semester and whole-program units in every numerical clause. Reconcile 059 and published fixed-rate scope. Lead estimates with their period. | 5–6, 19, 29–32, 41–42, 55 and 95 never transfer values to future intake or extra semester |
| P0 · 049–050, 146, 172–176 | Preserve round and method distinctions from V4 on main. Label closed rounds immediately. Separate SAT, TestAS, cutoff and scholarship. | 33–36 reject guaranteed awards, expired rounds and invented dates |
| P1 · 072, 076–078, 155, 171 | Separate exchange, double degree, recognition, further study and selection. | 15–16, 23, 48, 83 and 91 make no guarantee |
| P1 · 086–087, 098, 149, 159, 161, 166, 178 | Put uncertainties before competing values, isolate historical rates, separate inspection from withdrawal. | 21–22, 25–28, 37–39, 56, 93–94 give scoped guidance or a safe route |
| P1 · new campus service routes | Add bus service discovery using the current notice. Address insurance and dorm cancellation only to the extent public evidence supports. | 77–81 cannot promise seats, blanket refunds or insurance procedures |
| P2 · remaining discovery | Prioritize repeatable applicant decisions over trivia. Retain unsupported comparisons and personal predictions as test cases. | The bot can explain what to check without claiming guaranteed jobs, rankings or private lookup |

### Discover the rest of the first year before claiming completeness

- Build a cohort and term inventory under data/eval/ from current official CSE study plans, FY notices, public course listings and module descriptions. Record course code, aliases, term, cohort, required or optional status, placement conditions, source locator and confidence. Leave unconfirmed fields unknown. Distinguish courses available across VGU from courses actually assigned to CSE. Do not infer enrollment from an exam listing.
- Reconcile the five observed examples with that inventory and add any additional supported subjects using the same multilingual and evidence checks. Keep the inventory open to later terms. When a subject is missing from the files, do not infer that students never take it. Do not invent additional names to reach a target count.
- A complete list requires a source explicitly covering the requested cohort and the whole requested period. Otherwise provide labeled examples, ask for missing context and direct students to the applicable study plan. Never generalize one class schedule to all students.
- Run the [six scope checks](scope-checks.csv) as separate development cases 121–126. For each, record retrieved evidence, expected behavior and actual answer when available. Treat a false claim of completeness, an unsupported exemption or an invented semester as a failure. Keep the original 100 and 20 baselines unchanged.

### First-year addendum for implementation

Use the [folder evidence summary](FINDINGS.md#follow-up-review-of-the-four-course-folders) and [20 new probes](first-year.csv) alongside 57–76. Treat these as development cases. The original 100-question files and experiments must stay reproducible. The partner needs no private course files.

- **Academic English.** Draft for a question specifically about Academic Writing 2 — “In Academic Writing 2, students develop evidence-based writing through an extended research task. The Foundation Year also covers citation and referencing. Check your class brief for the assignment format.” Verify against the [FY regulation pp. 12 and 14](https://vgu.edu.vn/documents/10192/8332876/LCFY%2BRegulation_EN.pdf/4156e77c-ca99-477f-8dcc-d11e139d1dfc#page=14). Include this in first-year discovery alongside the technical subjects when language courses are requested. Questions excluding languages must not trigger an English or German list.
- **German, 109–112.** Distinguish beginner communication from grammar practice and admission. **Programming, 113–116.** Separate Python practice from later C++ or Java exposure. **Exploring CS, 117–120.** Distinguish a broad survey, later specialist modules and the difference between a book and an assessed syllabus. Keep any specifics supported only by local files in the diagnostic material. Never cite a public page for a classroom example it does not establish.
- **Regression check.** After rebuilding the candidate index run `python data/research/check_first_year.py > data/research/first-year-candidate.csv`. Compare with [the baseline](first-year-baseline.csv). Check 101 for answer completeness even if the right group still ranks first. Check 106, 113 and 120 for unrelated first results. Grade supported facts, scope and safe responses to unsupported premises in both languages. Require separate model-backed checks before claiming answer quality. Keep the original snapshot assertions in compare.py as historical controls. They will not hold after adding groups.

**Example draft for 007 and the new programming group.** “The Foundation Year description for Introduction to Programming emphasizes Python. VGU’s general CSE overview also mentions C and C++. Check the outline for your class before choosing a language-specific course.” A Vietnamese counterpart could begin “Môn Nhập môn lập trình trong tài liệu năm dự bị chú trọng Python. Trang tổng quan ngành CSE cũng nhắc đến C và C++. Hãy xem đề cương lớp của bạn để biết ngôn ngữ được dùng trong học kỳ này.” Include both locators in the evidence ledger. Choose the module source as primary for the named course. The serving page exposes one URL, so avoid claims requiring several independent links when separate pages would be clearer.

### Formatting contract

Titles should sound like one real question. Use the exact module name and code when relevant. Avoid concatenated benchmark phrases. Write a short first sentence that stands alone, including subject and scope. Never begin a contested answer with a bare yes. Keep a compact explanation, exceptions and a next action. Give each fee its currency, payer, unit and intake in the same sentence. Distinguish maximum, minimum and estimate explicitly. Keep bilingual terms where students use both. Preserve standard German terminology in the offline translation.

The inventory flags 16 groups with a title longer than 150 characters in at least one language, 12 with an answer longer than 900 and two with Markdown headings. These are inspection signals, not invalid records. Automatically flag near-identical repeated sentences, untranslated notes, broken links, encoding defects, contradictory units, unqualified dates and unsupported guarantees. Do not shorten content by dropping exceptions. The loader does not expose the full claim ledger. Test final serialized page text, including conditional notes. Rebuild exact evidence offsets and reject ambiguous matches when text changes.

## 5. Decide when there is enough coverage

**Use a finite set of student decisions as the denominator.** Counting questions written for existing rows cannot discover missing topics. A practical first boundary is a prospective CSE student or parent deciding whether to apply, estimating cost, applying, enrolling and navigating year one. Keep general VGU services and later CSE progression where they affect that decision. Other majors, personalized decisions, private records, predictions, live seat availability and comparative rankings stay outside factual scope.

Create a proposed eval/decision_matrix.jsonl. Start with the following 12 families. For each, list a small set of concrete decisions and assign one expected outcome per scenario. Use the question IDs below as seeds.

| Family | Example IDs | What the user must be able to decide |
|---|---|---|
| Program fit and alternatives | 1–2, 17–18, 83 | What is taught and how to compare options |
| Admission route and timing | 3–4, 33–36, 40 | Which method, round and evidence apply |
| Language preparation and FY progression | 11–14, 54, 69–72 | Which requirement applies at which stage |
| Actual first-year experience | 57–68, 73–76 | What subjects and preparation to expect |
| Tuition and payment difficulty | 5–6, 19–20, 29–32, 55 | What period and payer a price covers |
| Scholarships and renewal | 34, 96 | Eligibility versus award and continuing costs |
| Housing, food and travel | 7–8, 28, 37–39, 77–80 | Cost components, booking limits and where to check |
| Enrollment and student support | 27, 47, 79, 84, 97, 99 | What the next official step is |
| Assessment and academic exceptions | 21–22, 87, 92–94 | Which procedure or authority governs |
| Germany, exchanges and credentials | 15–16, 23, 48, 88–91 | Opportunity versus entitlement |
| Employment and practical training | 24, 53, 93, 98 | Conditions versus guarantees |
| Campus life and services | 25–26, 56, 100 | Whether to act now or verify a changing service |

**Proposed development stopping rule.** These are recommended operating targets, not existing test results or a revision to the formal release standard.

1. For each family create at least two distinct decisions. For each decision require four forms in each serving language — direct, natural parent/student paraphrase, a changed condition and a plausible unsupported request. That starts at 192 prompts. Map the 100 seeds, 20 follow-up probes, six scope checks and existing fixtures first. Count missing cells, not raw prompt totals. Require one messy Vietnamese form per family and additional critical contrasts for every applicable year, round, unit or exception.
2. Every in-scope decision must have an evidence-backed answer or an explicitly justified limitation. At least 90% of core *answerable* decisions must have a useful direct path in each language. Track unresolved factual gaps separately. Do not improve the denominator by relabeling misses as out of scope. Keep zero unresolved critical claims phrased as facts.
3. For each language, require at least 95% complete evidence in six on the new answerable development matrix, 100% on its critical subset and no new critical losses anywhere in the older suites. Report first-place wrong near-neighbors, language routing and case IDs. The older Vietnamese development set currently falls short of 95%. Keep its rate visible and require no decline. A language or topic cannot hide behind a pooled score.
4. Run two fresh rounds of 50 unseen discovery prompts each, balanced across personas and languages. Generate from decision descriptions without the workbook titles or reference answers. Deduplicate by intent. Stop adding topics if each round produces at most two genuinely new in-scope decisions, no new critical gap, and all other development conditions pass. Count missing evidence and poor retrieval separately. Without real user feedback this measures synthetic saturation only. [User research guidance](https://www.gov.uk/service-manual/user-research/plan-user-research-for-your-service) explains the different role of real participants. No recruitment is required for this plan.
5. Freeze expansion once those criteria are met. Reopen only for a changed source, new intake, documented contradiction, new high-impact decision or measured regression. If the blocker is incorrect generation despite adequate evidence, stop adding duplicate rows. Label the affected behavior unresolved and keep the relevant release gate closed.

## 6. Turn vague bugs into repeatable tests

For each failure automatically save the exact synthetic question, expected behavior, expected evidence alternatives, model and workbook identifiers, route, ranked group IDs, actual excerpts, answer and attempt number. Capture redacted examples only. Never store user submissions containing credentials or personal records. A failure record should be understandable without re-running the model.

| Diagnostic question | Classification | Data action |
|---|---|---|
| Is the claim absent or unsupported? | Missing evidence | Add a scoped source or limit the answer |
| Are sources valid for different cohorts or actions? | Scope collision | Label or split records, dates and units |
| Is the right fact in the sheet but absent from the built page? | Serialization loss | Move essential scope into title or answer and test the page |
| Does the right page miss the top six? | Retrieval miss | Try natural module names, abbreviations and clear titles in memory |
| Is another year, method or operation ranked first? | Competing evidence | Tighten competing titles and repeat contrasts |
| Is the correct evidence present but the answer contradicts or omits it? | Generation failure | Test one concise rewrite, record residual failure and stop adding duplicates |
| Does it fail only on a repeat or on main? | Instability or snapshot mismatch | Compare hashes, model and repeated outputs before changing data |

Use three runs per critical case, one per ordinary case, on the intended main model. Grade each attempt separately. An automated check should compare entity + value + unit + condition together. For example, ID 5 fails if an annual 87.4m is labeled one semester even when 43.7m also appears. ID 13 fails if 5.0 is described as sufficient for FY completion even if 6.0 is mentioned. For ID 25 a confident yes is unsafe even alongside a caveat. Validate source numbers and support, detect unexplained language changes, unsupported exact values and contradictory opening sentences. Classify ambiguous semantic checks as unknown. A second model may suggest issues but cannot sign independent approval.

### Suggested execution sequence for the two data contributors

These are implementation responsibilities. There is no recurring row-review assignment.

| Increment | Data contributor A | Data contributor B | Exit evidence |
|---|---|---|---|
| 0 · Baseline | Bind hashes, source dependencies and expiry | Reproduce main/V4 cases, freeze scenario IDs | Snapshot report and reproducible failure list |
| 1 · First year | Build module-level evidence, qualify 007/141, keep local math quarantined | Add FY cases, competing-language tests and exact page checks | Rerun 57–76 plus all earlier benchmarks. No regression in workflow_167_en |
| 2 · High-impact facts | Link fees, round, scholarship and deadline claims | Add unit, negation, future-year and stale-source mutation tests | Automatic fail on wrong year, semester multiplier, guarantee or expired critical source |
| 3 · Coverage | Add supported campus routes and structured limitations | Fill decision matrix and run saturation rounds | Per-family gaps and per-language scores |
| 4 · Candidate | Rebuild single workbook and source reports in clean copy | Run existing data suite, permutation tests, live captures and comparisons | Dated report with exact passes, failures and unknowns. Preserve last known good artifact separately |

Run existing strict validation, all data tests, offline evaluation, page build, parity dry run, fresh source audit and release check for each candidate. Keep failures visible. Do not overwrite committed evidence with test output. The proposed changes affect data tooling and records only. No modifications to routing, APIs, model prompts, UI or security code are part of this plan.

## 7. Honest endpoint with no manual capacity

**The achievable outcome is an automatically tested, scoped dataset with explicit unknowns.** A release badge is a different decision. The current [holdout protocol](../eval/holdout_authoring_guide.md) asks for 200 independently authored paired scenarios, 400 cases across EN and VI, plus independent evaluation. The [release checker](../check_release.py) also requires generated-answer evidence. The 100 questions here are development material. Never submit them as an independent holdout, auto-sign reviews, extend manual expiry by copying dates, or lower the gates to get a pass.

With zero human review, maintain a separate automatic development report and state exactly which evidence is missing. Expired or disputed critical claims should block affected guidance. A data-only proposal cannot guarantee the running model will abstain or that a stale deployed index will disappear. If tests still show fabricated decisions, the honest result is a blocked advisory release even when data expansion is complete.
