# CSE Foundation Year study guide

The server loads year1.json next to pages.json during startup. Keep both files and maintenance/current.json together. The guide supplements the generated workbook index for explicit learning questions. It has nine bilingual topic entries and one overview. It does not change the workbook or the number of indexed workbook pages. Rebuild pages with scripts/build_pages.py before running the tests. Restart the server after a successful refresh to load the new snapshot.

The student-run [VGU Share CSE directory](https://vgushare.org/programs/cse) supplies topic labels only. The [Foundation Year regulations](https://vgu.edu.vn/documents/10192/8332876/LCFY%2BRegulation_EN.pdf/4156e77c-ca99-477f-8dcc-d11e139d1dfc) cover placement and academic English on pp. 9–10 and 14, technical English and German on p. 15, and programming, CS, IT, business and the project on pp. 17–18. English Skill and English/German are broad labels. The directory cannot establish a mandatory course list.

Class examples summarize programming lectures 3–5 and Lab 02, academic writing and citation materials, and beginner German introductions and classroom practice. Applied Math uses class notes on probability and distributions. No equivalence to Engineering Mathematics 2 is assumed. Class examples have an empty public URL and must not be linked to an official syllabus. Store no raw course files, names or marks. No exams or exemptions are predicted.

## Refresh and recovery

Edit maintenance/master/year1.json and pin its UTF-8 LF SHA-256 in maintenance/evidence.json when updating the approved summaries. Never edit the generated year1.json directly. The same maintenance run that builds the workbook filters each topic by its dependent groups in both languages. The overview depends on all the topics it summarizes. Official descriptions also require an exact match to the pinned Foundation Year regulation. Business, IT, technical English and the project use the general FY group and full regulation fingerprint because they lack dedicated workbook groups. The class examples are pinned summaries, not independently verified official claims.

A changed or unavailable document withholds dependent summaries. The next matching run rebuilds from the master and reports restored topics. The guide participates in the same file replacement and rollback as the workbook. If the guide, index and maintenance manifest disagree, the server disables the guide and uses workbook retrieval. An already running process retains its in-memory snapshot until a restart.

## Tests

The workbook maintenance metrics cover workbook pages only. Test this guide with python -B -m unittest discover -s tests and the workbook with python -B -m unittest discover -s data/tests.

Single-topic requests and overviews use the bilingual text directly with no inference. Multi-topic study questions use a short comparison prompt and the backend's conversation history. Other requests continue through normal workbook search. The guide is not an authority for exams, course requirements, pricing or exemptions.
