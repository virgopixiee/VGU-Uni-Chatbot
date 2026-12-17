# What the CSE chatbot gets wrong and why

17 December 2026 · data research only · [implementation plan](PLAN.md) · [100 questions](question-bank.csv)

**The clearest failure is scope.** A broad program description, one named course and one student's class can all be reported faithfully and still answer different questions. The bot frequently loses the distinction. Changing every C/C++ reference to Python would introduce another error.

## What a student actually sees

I used the local main snapshot 4132ae0 (342 pages) and the data checkout f9649d7 (362 pages). The tracked application code is identical between them. I read main's workbook directly from Git and called the real loader, language selector, ranker and main.chat with local Ollama. No edits to either serving workbook, no UI simulation and no private course documents sent to a cloud service. The model was the installed gemma3:1b, digest starting 97558784, with application settings otherwise using the ordinary chat path. The configured default is 4b. The user's actual runtime model remains unknown. A branch identifies code and data, not the model or a possibly stale index.

### Reproducible symptoms

IDs refer to [the question bank](question-bank.csv). Numbers in the ranking files are numeric group IDs. The following are observations from saved responses, never university advice.

| ID | Main observation | What the trace establishes |
|---|---|---|
| 57–58 | A parent asking what is taught in year one got Java and advanced topics. Vietnamese output included internship and thesis. | Broad overview 141 appeared in both lists. No dedicated list of first-year courses. |
| 59–61 | Claimed calculus dominates Applied Math, then invented a five-chapter sequence including geometry. | The first six sources for 59 start with 141 and 144. They cannot establish a textbook syllabus. |
| 63–65 | English and Vietnamese programming questions got C/C++. 60SCI025 was described as relational databases. | 007 ranked first for both language questions. The named course was missing. A citation on the database answer gave a false sense of support. |
| 69–70 | Claimed A1.1 as an admission prerequisite and compulsory completion of all four German courses before year two. | Course level, graduation and first-year timing were confused. Scholarship and master's records led the Vietnamese result. |
| 72 | Said FY credits counted toward 180 ECTS. | Group 004 ranked first and explicitly says the opposite. A retrieval success can still produce an inverted answer. |
| 3–4 | English gave 7480101. Vietnamese gave the program name without the code. | Group 006 was sixth in English and absent in Vietnamese. |
| 5 | Reported 87.4m for one semester and showed a multiplication by two. | Semester and annual figures competed. The first source had the correct semester amount. |
| 23, 25, 31 | Guaranteed Germany, allowed Saturday library entry at 17:30, and assigned 2026 tuition to 2027. | Conditional, conflicting and year-limited evidence became certainty. |
| 33 | Answered an SAT question with a paper TestAS threshold. | Main ranked 047 first. V4 added 172 and ranked it first. All three V4 trials gave 1150 for that supplementary round. |
| 77 | Claimed no school bus from HCMC and referred to a library. | An official bus page exists. Absence from the dataset became a categorical denial. |

The earlier report's aggregate retrieval scores describe V4. Main has 171 groups and lacks 172–181. For these 100 questions, **96 top results and 72 entire ordered lists were identical** across the two branches. The data update helps some new topics but leaves the first-year issue intact. Both routed question 43, informal unaccented Vietnamese about dorms, to English. Group numbers are useful for debugging, not a substitute for checking the actual passage.

### Official evidence versus classroom evidence

| Claim | Evidence checked | Conclusion for the data team |
|---|---|---|
| First programming language | [VGU CSE overview](https://tuyensinh.vgu.edu.vn/en/chuong-trinh-dai-hoc/khoa-hoc-may-tinh) gives C/C++ examples. [Foundation Year regulations pp. 17–18](https://vgu.edu.vn/documents/10192/8332876/LCFY%2BRegulation_EN.pdf/4156e77c-ca99-477f-8dcc-d11e139d1dfc#page=17) identify Python emphasis in Introduction to Programming. [VGU Moodle course listing](https://moodle.vgu.edu.vn/course/index.php?categoryid=270) connects 60SCI025 and 60SCI026 to the two course names. | Lead with the named course when asked about it. Preserve the overview's scope. No claim that every cohort uses only one language. |
| Exploring Computer Science | Same regulation describes a survey including data representation, algorithms, networking and AI. Local lecture material adds concrete examples. | Separate the survey from the programming course. Do not infer a sequence, prerequisites or teaching hours. |
| Applied Math | [FY regulations p. 16](https://vgu.edu.vn/documents/10192/8332876/LCFY%2BRegulation_EN.pdf/4156e77c-ca99-477f-8dcc-d11e139d1dfc#page=16) discuss probability in Engineering Mathematics 2. The supplied book and student report support a probability-focused class. | I could not establish that these are the same named module. Do not equate them or certify chapters 1–5 for all students. |
| German | [FY regulations pp. 10 and 15](https://vgu.edu.vn/documents/10192/8332876/LCFY%2BRegulation_EN.pdf/4156e77c-ca99-477f-8dcc-d11e139d1dfc#page=10) distinguish compulsory courses from when they must be finished. German 1 starts at A1.1. | A class starting level does not establish an admissions rule. Check current applicability before publishing a requirement. |
| IELTS | [FY regulations pp. 2 and 6](https://vgu.edu.vn/documents/10192/8332876/LCFY%2BRegulation_EN.pdf/4156e77c-ca99-477f-8dcc-d11e139d1dfc#page=6) give a completion standard and two August references. | Keep admission, placement, completion and submission dates separate. Preserve the caution in 040. Check whether different actions explain the dates. |
| Saturday hours | [Library regulations](https://library.vgu.edu.vn/regulations/) give 18:00. [Library FAQ](https://library.vgu.edu.vn/faq/) gives 17:00. | 161 already records both. The safe first sentence for 17:30 is that access cannot be confirmed. No vote between URLs. |
| Tuition | The [CSE page](https://tuyensinh.vgu.edu.vn/en/chuong-trinh-dai-hoc/khoa-hoc-may-tinh) labels 42.6m for 2025. The [undergraduate fee table](https://vgu.edu.vn/lo/tuition-fees/for-bachelor-programs) lists 43.7m domestic and 65.55m international for 2026 CSE per semester and discusses fixed rates. | Different intakes explain these prices. Reconcile 059 with the current table and binding decision before extending the fixed-rate answer. Never treat academic year 2026–27 as intake 2027. |
| SAT | [Scholarship page](https://tuyensinh.vgu.edu.vn/hocbong) lists a Type C SAT band starting at 1280. V4 group 172 labels 1150 for a specified admission round. | Distinguish eligibility, selection, scholarship and guarantee. The 1150 comparison uses the workbook label. |
| Internship | [CSE examination annex, Art. 6](https://vgu.edu.vn/documents/10192/2362585/CSE%2BSpecific%2BExam%2BRegulation-Annexes%2BA-B.pdf/18585d97-0158-435f-957f-90e4ea0325a3#page=5) states three months. The [program student page](https://csprogram.vgu.edu.vn/Current_students.php) was search-indexed with 14 weeks. The latter page could not be opened directly. | Keep 086 conditional. Calendar months and teaching weeks have different meanings. Do not assign a personal deadline. |
| Bus | [VGU bus service](https://vgu.edu.vn/vi/bus) points to 2026–27 details. | Add service discovery and where to check. Do not promise today's seat, fare or pickup. |

These are targeted spot checks. They cannot establish that every VGU page is current. The external student [VGU versus HCMUS discussion](https://www.reddit.com/r/vozforums/comments/1lcx6r7/vgu_hay_hcmus/) informed the comparison and Germany questions only. No forum claim is treated as policy.

### What I checked on the Mac

I inspected selected text and tables of contents from the files you identified. No originals, student lists, marks, exams, or answer keys are bundled. The exact intake and section were not supplied.

- **AppliedMath.pdf** is Anthony Hayter's *Probability and Statistics for Engineers and Scientists*, fourth edition, PDF pages 5 and 9–10. Chapters 1–5 move from probability rules through random variables, discrete and continuous distributions, to the normal distribution. Descriptive statistics starts in chapter 6. The book establishes chapter contents. Your report establishes the range covered in your class. Neither establishes exam scope elsewhere.
- **Intro to Programming** lecture 3 p. 1, lecture 4 p. 2 and lecture 5 p. 1 show Python control flow, functions and collections. The first two identify 60SCI025. This agrees with the course-specific regulation.
- **Exploring CS** lectures 1–3 cover a CS overview, operating systems and number systems. A file being in that folder alone does not establish required content.
- **German** Einheit 1 materials show introductions and verb practice. These are examples of classroom activities, with no basis for claiming a required placement or future exam content.

## How the experiment was designed

I used [CheckList](https://aclanthology.org/2020.acl-main.442/) to separate basic functionality, wording changes and meaning-changing contrasts. [SQuAD 2.0](https://aclanthology.org/P18-2124/) motivates near-miss questions with plausible but wrong answers. [Ragas faithfulness](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/) motivates checking each output claim against its retrieved evidence. A faithful answer can still repeat an outdated source, so the plan checks source applicability separately.

The 100 synthetic discovery questions include 70 student and 30 parent prompts, 52 English and 48 Vietnamese. There are 12 basics, 16 natural questions, 12 contrasts, 8 informal inputs, 8 boundary cases, 20 first-year questions and 24 broader discovery questions. These are exploratory cases written with knowledge of the project. They cannot serve as independent certification or establish real demand. The bank uses a dash when a group target was deliberately left open. Some require clarification, others need new evidence.

### Experiment without changing serving data

I inserted five bilingual examples into memory alongside V4 using the unchanged ranker. The negative identifiers in [the first run](ranking.csv) and [the second run](focused.csv) represent a first-year overview (−1), programming (−2), Exploring CS (−3), German (−4), and an explicitly illustrative math topic record (−5). These are diagnostics, incomplete as release records. The synthetic local math URL is never valid for publication. No raw course files are part of this test.

| Test | Initial wording | More specific titles |
|---|---:|---:|
| All targeted candidate IDs retrieved in correct language for 15 selected first-year questions | 10/15 | 12/15 |
| English development complete evidence in six | 617/662 | 618/662 |
| Vietnamese development | 555/662 | 555/662 |
| EN + VI eval | 46/53 | 46/53 |
| EN + VI acceptance | 40/40 | 40/40 |

The first version displaced evidence for **workflow_167_en**, a critical thesis-extension question. The second used more specific module titles and avoided that observed loss. The three remaining misses were IDs 66, 73 and 74. The second version improved 58, 65 and 75 but lost 74. The 15 targeted IDs were chosen for the experiment. A hit only measures presence of the proposed record. Focused titles were adjusted after the first run. Neither experiment measures blind accuracy or all release gates.

In the first 56 V4 questions, eight were repeated twice more. IDs 5 and 33 gave the expected amount or threshold in all three trials. **All three attempts each** on IDs 13, 25 and 31 endorsed the wrong completion rule, claimed access despite conflicting hours, or reused an older fee for a future intake. Group 055 or 161 was already first for 13 and 25. These are high-value regression tests even if the team changes no data. Model randomness, different corpora and small sample sizes prevent attributing a single better response to a data edit alone.

### What happened after adding the proposed topics

The 13 live candidate prompts use the same questions as a subset of main, with V4 plus temporary records. This compares two bundles and is **not** a controlled estimate of the effect of titles alone. The ranking CSV provides the controlled V4 comparison.

| IDs | Model behavior with temporary records | Decision |
|---|---|---|
| 57, 58 | Named programming and Exploring CS. Still included German when specifically asked to exclude languages. | Separate language and subject lists. Check exclusions. |
| 59, 60 | Mentioned probability. Vietnamese output still cited unrelated fee information. | Topic recall improved, scope and citations remain unsafe. |
| 63, 64 | Programming page ranked first. Both failed to name Python in the response. | A title match does not prove the question was answered. |
| 65 | Correctly associated the module with Python programming. | Retain as a module-code regression. |
| 66, 67 | 66 asserted Python and invented study hours. 67 described a broader survey. | Contrast the modules explicitly in each language. |
| 69, 70 | 69 blurred prior knowledge and completion. 70 answered with scholarship GPA. | No basis for admission or timing claims from these responses. |
| 74, 75 | Misidentified 60SCI026 and drifted into scholarships on a probability question. | Preserve these failures in development and check competing records. |

### Reproduction and evidence

Run from the repository root with the supplied dependencies plus pytest. The live scripts expect an existing local Ollama instance with gemma3:1b at the indicated loopback port. Use one at a time. Redirect into a disposable copy when preserving the original evidence. The two live branches in compare.py overwrite their own captures. The baseline script expects the 362-page V4 index built for this checkout.

```sh
PYTHONPATH=.:data python data/research/compare.py
PYTHONPATH=.:data python data/research/compare.py --focused
PYTHONPATH=.:data python data/research/inventory.py
# Port 21547
PYTHONPATH=. python data/research/probe.py --live > /tmp/vgu-replay.jsonl
# Port 21548
PYTHONPATH=.:data python data/research/compare.py --main-live
# Port 21549
PYTHONPATH=.:data python data/research/compare.py --focused --candidate-live
```

- [Main raw answers](main-live.jsonl) · [V4 raw answers](live.jsonl) · [candidate raw answers](candidate-live.jsonl). All 35 + 72 + 13 calls returned responses. These are fallible model outputs. Do not import them into the knowledge base.
- [Initial experiment](trial.log) · [focused experiment](focused.log) · [V4 model metadata](model.log) · [main metadata](main-run.log) · [candidate metadata](candidate-run.log).
- [Group inventory](group-inventory.csv) combines source dependency, expiry, format signals and retrieval exposure. The 100-prompt counts reflect this test mix, not student traffic. The preferred question file is [question-bank.csv](question-bank.csv). The raw questions.psv and saved responses preserve the initial exploratory references. IDs 17 and 18 were corrected in the bank because 032 concerns IC Design, not AI or security. Treat group hints as search leads. Do not score the raw all_targets field as correctness.

## Follow-up review of the four course folders

The first investigation missed Academic English. This follow-up sampled teaching materials inside all four named folders. It did not inspect every file or use private account credentials, grades, individual submissions or exam keys. These observations describe examples from one collection. They do not establish every student's syllabus, current timetable or assessment.

| Folder | Material actually inspected | Useful distinction |
|---|---|---|
| Academic English | Academic Writing 2 (AE4) week 1 slides 2–5 and 13, week 2 slides 1–5, week 4 slides 1 and 9, Foundation Year literature-search training pp. 2 and 45, Zotero guide pp. 2–6 and VGU APA guide p. 17 | Research and evidence-based writing, organizing cause and effect, evaluating sources, plagiarism awareness, quoting and citing. APA 7 and Zotero appear as learning resources. They do not establish a universal style or software requirement. |
| German | A1.1 Unit 1 introductions and conjugation, Unit 2 numbers slides, Unit 3 café exercises and making plans, Unit 4 food, negation and accusative articles | Practical speaking and grammar examples. Do not infer enrollment prerequisites, assessment questions or a common pace. |
| Intro to Programming | Lectures 2–5 and Lab 02 pp. 2 and 40 | Python basics, branching, loops, functions, collections and practice with input and stopping conditions. Distinguish these concrete examples from the program-level language list. |
| Exploring CS | Lectures 1–3, including lecture 2 p. 42, plus visually inspected textbook handout contents pp. 3, 5–6 in PDF order | Computing concepts and problem solving, processes, scheduling, concurrency and number systems. Formal languages and automata appear in the handout. A contents page does not prove those chapters were taught. |

[Foundation Year regulations pp. 12 and 14](https://vgu.edu.vn/documents/10192/8332876/LCFY%2BRegulation_EN.pdf/4156e77c-ca99-477f-8dcc-d11e139d1dfc#page=14) substantiate citation instruction and an extended evidence-based task in Academic Writing 2. The local slide label AE4 is useful search vocabulary but does not establish universal placement. The current 036 says only that writing is developed. Group 107 broadly confirms library support.

I ran the [20 additional probes](first-year.csv) against V4 retrieval. All 20 routed to the intended language. Question 101 retrieved 036 first but its answer lacks the specific skill. Question 106 about citing a source retrieved a tuition-deferral record first. Question 113 about Python loops retrieved TestAS weighting first. Question 120 about the difference between modules retrieved application steps first. See [ordered rankings](first-year-baseline.csv). These are additional retrieval observations, separate from the original 120 generated responses.
