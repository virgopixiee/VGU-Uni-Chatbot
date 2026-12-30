# Questions & Unresolved Items for VGU

Running audit of `data/curated/knowledge_base.xlsx` (247 groups). Updated cumulatively per batch.

## Summary Tally
| Batch | Branch | Groups | Claims Checked | Confirmed | Outdated | Contradicted | Not Found | Page Unreadable | Open Questions Added |
|---|---|---|---|---|---|---|---|---|---|
| Batch 01 | `claude/verify-batch-01` | 13 | 40 | 36 | 0 | 4 | 0 | 0 | 4 |
| Batch 02 | `claude/verify-batch-02` | 16 | 51 | 50 | 0 | 1 | 0 | 0 | 2 |
| Batch 03 | `claude/verify-batch-03` | 14 | 58 | 58 | 0 | 0 | 0 | 0 | 1 |
| Batch 04 | `claude/verify-batch-04` | 10 | 35 | 35 | 0 | 0 | 0 | 0 | 1 |
| Batch 05 | `claude/verify-batch-05` | 18 | 74 | 74 | 0 | 0 | 0 | 0 | 3 |
| Batch 06 | `claude/verify-batch-06` | 12 | 28 | 28 | 0 | 0 | 0 | 0 | 2 |
| Batch 07 | `claude/verify-batch-07` | 17 | 62 | 62 | 0 | 0 | 0 | 0 | 3 |
| Batch 08 | `claude/verify-batch-08` | 14 | 18 | 18 | 0 | 0 | 0 | 0 | 2 |
| Batch 09 | `claude/verify-batch-09` | 15 | 52 | 52 | 0 | 0 | 0 | 0 | 2 |

## Batch 01 — Tuition (`claude/verify-batch-01`)

### [Q-01.1] `cse_118_delay_documents`, `cse_119_delay_submission`, `cse_120_delay_timeline` — Conflicting VI and EN Tuition-Extension Instructions
- **Issue type**: `contradicted` (conflicting sources)
- **Claim**: Tuition payment extension form/submission procedure (online Google Form vs. downloadable PDF with parent/guardian signature + Room 218 / email), ASA contact (`studentaffairs@vgu.edu.vn`, ext. `20214` vs. `asa.ticket@vgu.edu.vn`, ext. `70147`), and response window (`5–7` vs. `5` working days).
- **Checked URL(s)**: `https://vgu.edu.vn/vi/gia-han-hoc-phi` and `https://vgu.edu.vn/en/gia-han-hoc-phi` (plus linked PDF `https://vgu.edu.vn/documents/48694/10633277/20250715-Tuition+Fee+Payment+Delay.pdf/339369d4-99cc-4d13-b10a-cb4c0c61eb45` and Decision 239/QĐ-ĐHVĐ Art. 10.4)
- **Finding**: Both official VGU pages render live via JS, and directly contradict each other:
  - The Vietnamese page (`/vi/gia-han-hoc-phi`) directs students to an online Google Form (`https://docs.google.com/forms/d/e/1FAIpQLScNoz-lvRWvUH2lj4zTv22cnr9IJ2RuFUPz8a7VyW99eYmDYw/viewform?pli=1`), states ASA responds in `5-7 ngày làm việc` (`5–7 working days`), and lists `studentaffairs@vgu.edu.vn` / `0274 2220990 (ext. 20214)`.
  - The English page (`/en/gia-han-hoc-phi`) directs students to download `20250715-Tuition+Fee+Payment+Delay.pdf`, obtain parent/guardian confirmation, and submit either hard copy to Room No. 218 or soft copy PDF to `asa.ticket@vgu.edu.vn`, states `within 5 working days`, and lists `asa.ticket@vgu.edu.vn` / `0274 2220990 (ext. 70147)`.
  - Meanwhile, Decision 239/QĐ-ĐHVĐ Art. 10.4 states the request + payment plan goes to the program's Academic Coordinator and then to ASA and Finance at least 2 weeks before the deadline.
- **Question for VGU (Academic and Student Affairs Department — ASA & Finance – Accounting Department)**: Which tuition-extension workflow is currently authoritative (the online Google Form on `/vi/gia-han-hoc-phi` or the downloadable PDF + Room 218/`asa.ticket@vgu.edu.vn` workflow on `/en/gia-han-hoc-phi`), which ASA email/extension is active (`studentaffairs@vgu.edu.vn` ext. `20214` vs. `asa.ticket@vgu.edu.vn` ext. `70147`), and is the official SLA `5` or `5–7` working days?

### [Q-01.2] `cse_118_delay_documents` — Academic Coordinator Role in Decision 239 Art. 10.4 (VN vs. EN)
- **Issue type**: `scope_clarification`
- **Claim**: `[tuition_extension_payment_plan]` Under Decision 239 Art. 10.4, the delayed-payment request and payment plan are sent to the program coordinator for their opinion before submission to ASA and Finance.
- **Checked URL(s)**: `https://vgu.edu.vn/documents/14921/13564693/QUY+CHE+HP_VN.pdf/32d3d283-0872-4359-87d1-fe05ed2c092f` (PDF p. 10, Art. 10.4) and `https://vgu.edu.vn/documents/14921/13564693/20260325_239_QD-DHVD_Tuition+fee+Regulation_EN.pdf/45b221b0-22e3-4482-b3aa-9f66b7268f37` (PDF p. 9, Art. 10.4)
- **Finding**: The Vietnamese Decision 239 states `"phải được gửi xin ý kiến Điều phối viên CTĐT"` (seek the opinion of the Academic Coordinator), whereas the English translation states `"must be approved by the program's Academic Coordinator"`.
- **Question for VGU (ASA & Finance – Accounting Department)**: Does the Academic Coordinator provide advisory input/comment or formal approval before a delayed-payment request is forwarded to ASA and Finance?

### [Q-01.3] `cse_059_fixed`, `cse_145_tuition_and_fees`, `cse_157_tuition_2025` — Admissions Page Cohort Label Mismatch & 2027 Intake Rates
- **Issue type**: `scope_clarification`
- **Claim**: CSE admissions overview pages vs. Decision 239/QĐ-ĐHVĐ cohort tuition rates (2024/2025/2026) and absence of published 2027 intake tuition rates.
- **Checked URL(s)**: `https://tuyensinh.vgu.edu.vn/en/chuong-trinh-dai-hoc/khoa-hoc-may-tinh`, `https://tuyensinh.vgu.edu.vn/chuong-trinh-dai-hoc/khoa-hoc-may-tinh`, and `https://vgu.edu.vn/documents/14921/13564693/QUY+CHE+HP_VN.pdf/32d3d283-0872-4359-87d1-fe05ed2c092f` (PDF pp. 12–13, Phụ lục 1)
- **Finding**: The EN CSE admissions page (`tuyensinh.vgu.edu.vn/en/...`) still displays 2025 rates (`42,600,000` / `63,900,000 VND`) labeled `students entering 2025`, whereas the VI CSE admissions page (`tuyensinh.vgu.edu.vn/chuong-trinh-dai-hoc/khoa-hoc-may-tinh`) displays the 2026 rates (`43.700.000` / `65.550.000 VND`) under an outdated heading `Mức học phí áp dụng cho sinh viên khóa tuyển 2024` (Decision 239 Appendix 1 lists 2024 as `40.900.000` / `61.400.000 VND`). Additionally, Decision 239 Appendix 1 covers intakes 2020–2026 only and does not list 2027 intake tuition rates.
- **Question for VGU (Marketing & Student Recruitment / Finance – Accounting Department)**: Can VGU update the cohort heading on the Vietnamese CSE admissions page (`khóa tuyển 2024` → `2026`) and publish approved tuition rates for the 2027 intake once decided?

### [Q-01.4] `cse_058_international`, `cse_062_partner_fee`, `cse_145_tuition_and_fees` — Income-Group Wording & Partner Fee Due Date
- **Issue type**: `scope_clarification`
- **Claim**: International student eligibility wording (`middle and lower-middle income` vs. `lower-middle-income and low-income`) and due date for the EUR 560 CSE partner-university training fee.
- **Checked URL(s)**: `https://vgu.edu.vn/documents/14921/13564693/VN_ANNOUNCEMENT_The+list+of+middle+and+lower-middle+income+countries.pdf/08c708b9-614e-469b-83b2-e76d1398ed63`, `https://vgu.edu.vn/documents/14921/13564693/20260325_239_QD-DHVD_Tuition+fee+Regulation_EN.pdf/45b221b0-22e3-4482-b3aa-9f66b7268f37` (Art. 9.3), and `https://vgu.edu.vn/en/tuition-fees/for-bachelor-programs` (§4)
- **Finding**: Decision 239 VN (Art. 9.3) and the Finance notice title translate the World Bank group as `"thu nhập trung bình và dưới trung bình"` (`"middle and lower-middle income"`), while Decision 239 EN (Art. 9.3) states `"lower-middle-income and low-income countries"` (and the 75-country table includes low-income and lower-middle-income countries). Also, `for-bachelor-programs` §4 lists `560 EUR` directly for ECE while pointing CSE to the Regulations PDF, and neither Appendix 5 nor the webpage specifies which semester/due date the EUR 560 CSE partner fee is collected.
- **Question for VGU (Finance – Accounting Department)**: Can VGU align the English/Vietnamese phrasing on the country-list notice (`lower-middle-income and low-income`), display `560 EUR` directly in the CSE row on `for-bachelor-programs` §4, and confirm the billing semester/due date for the EUR 560 CSE partner-university training fee?

## Batch 02 — Admission Part 1 (`claude/verify-batch-02`)

### [Q-02.1] `cse_173_m4_scoring_rules_quota_2026` — Conflicting TestAS Exam Fee (`105 EUR` vs. `3,000,000 VND`)
- **Issue type**: `contradicted` (conflicting sources)
- **Claim**: `[admissions_test_fees_2026]` 2026 TestAS fee is 105 EUR per session.
- **Checked URL(s)**: `https://tuyensinh.vgu.edu.vn/nhaphoc-1` (M1 §1) and `https://vgu.edu.vn/documents/14921/13564693/QUY+CHE+HP_VN.pdf/32d3d283-0872-4359-87d1-fe05ed2c092f` (PDF p. 17, Phụ lục 6; also EN PDF p. 16 Appendix 6)
- **Finding**: `tuyensinh.vgu.edu.vn/nhaphoc-1` (M1 §1) states `"Lệ phí thi TestAS là 105 EUR mỗi thí sinh cho mỗi đợt thi, được thanh toán trực tiếp trên hệ thống của TestAS"` (while the 16/05/2026 session uses VGU registration and emailed payment instructions). Meanwhile, Decision 239/QĐ-ĐHVĐ (25/03/2026) Appendix 6 (`Lệ phí thi tuyển sinh (VND)`) lists `"Lệ phí thi TestAS trên máy tính: 3.000.000"` (`Digital TestAS Exam: 3,000,000 VND`) without mentioning 105 EUR. Both sources agree on `1,000,000 VND` for VGU ETEST / V-ETEST.
- **Question for VGU (Marketing & Student Recruitment / Finance – Accounting Department)**: Which TestAS fee applies to VGU-hosted Digital TestAS sessions (such as the 16/05/2026 session) versus direct TestAS-portal registration — `105 EUR` or `3,000,000 VND`?

### [Q-02.2] `cse_163_m2_documents`, `cse_173_m4_scoring_rules_quota_2026` — Web Page Clarifications (`nhaphoc-1` M2 Tie-Breaker Copy-Paste & Supplementary M2 Exam Certificate)
- **Issue type**: `scope_clarification`
- **Claim**: Method 2 tie-breaker wording on `nhaphoc-1` and supplementary M2 document requirements (`nhaphoc-1` vs. `post2026`).
- **Checked URL(s)**: `https://tuyensinh.vgu.edu.vn/nhaphoc-1` (M2 §3) and `https://tuyensinh.vgu.edu.vn/post/th%C3%B4ng-b%C3%A1o-tuy%E1%BB%83n-sinh-b%E1%BB%95-sung-n%C4%83m-2026` (§5)
- **Finding**: On `nhaphoc-1` under Method 2 §3 (`Yêu cầu xét tuyển`), the first bullet appears to be copied from Method 1 (`"xếp hạng từ cao đến thấp theo kết quả tổng hợp của bài thi đầu vào ... ưu tiên thí sinh có điểm bài thi kiến thức khối chuyên ngành cao hơn"`), even though Method 2 uses high-school records rather than an entrance test. Additionally, `post2026` §5 explicitly requires `Giấy chứng nhận kết quả thi tốt nghiệp THPT` for Vietnamese high-school graduates applying under Method 2, 3, 4, or 5 in the supplementary round, whereas `nhaphoc-1` M2 §2 lists only ID/passport, grade 10–12 records, and English certificate (with graduation certificate in the general checklist).
- **Question for VGU (Marketing & Student Recruitment / ASA)**: What is the actual Method 2 tie-breaker rule (since M2 has no entrance-exam Subject Module), and should M2 applicants also upload their THPT graduation exam result certificate per the supplementary notice?

## Batch 03 — Admission Part 2 & English Requirement (`claude/verify-batch-03`)

### [Q-03.1] `cse_054_school_english`, `cse_172_m4_sat_2026_thresholds`, `cse_176_admissions_cutoffs_m4_guide` — EN CSE Page Stale 7.5/10 English Average & 2027 Intake Figures
- **Issue type**: `scope_clarification`
- **Claim**: 2026 CSE three-year high-school English average (`≥ 8.0/10` for M2/M5 on `nhaphoc-1`) and 2027 intake thresholds/cutoffs (unpublished).
- **Checked URL(s)**: `https://tuyensinh.vgu.edu.vn/nhaphoc-1`, `https://tuyensinh.vgu.edu.vn/en/chuong-trinh-dai-hoc/khoa-hoc-may-tinh`, and `https://tuyensinh.vgu.edu.vn/post/th%C3%B4ng-b%C3%A1o-tuy%E1%BB%83n-sinh-b%E1%BB%95-sung-n%C4%83m-2026`
- **Finding**: All 2026 VGU admission notices (`nhaphoc-1`, `09/07/2026` floor notice, `10/08/2026` Round 1 cutoff notice, and `26/08/2026` supplementary notice) consistently specify `≥ 8.0/10` three-year high-school English average for CSE under Methods 2 and 5 (`7.5/10` for BCE only). However, the English CSE program overview page (`tuyensinh.vgu.edu.vn/en/chuong-trinh-dai-hoc/khoa-hoc-may-tinh`), which is still labeled `2025`, displays the older 2025 figure `≥ 7.5/10`. Additionally, no 2027 intake admission thresholds or cutoffs are published yet.
- **Question for VGU (Marketing & Student Recruitment / Admissions)**: Can VGU update the English CSE program page (`tuyensinh.vgu.edu.vn/en/chuong-trinh-dai-hoc/khoa-hoc-may-tinh`) from the 2025 `≥ 7.5/10` figure to `≥ 8.0/10` when updating to 2026/2027 rules, and confirm when 2027 intake thresholds and deadlines will be published?

## Batch 04 — Scholarship (`claude/verify-batch-04`)

### [Q-04.1] `cse_181_exchange_daad_wus_funding`, `cse_147_scholarship_policy` — `tuyensinh.vgu.edu.vn/hocbong` vs. Decision 213/QĐ-ĐHVĐ (Corporate Awards, Year 2+ Type C Quota, and 2027 Updates)
- **Issue type**: `scope_clarification`
- **Claim**: Compatibility of corporate awards with VGU Talent Scholarships (`hocbong` §5 vs. Decision 213 Art. 10.1), Year 2+ Type C award quota (`10%` on `hocbong` vs. `5%` in Decision 213 Art. 8.2), and annual DAAD/WUS/Full Merit updates.
- **Checked URL(s)**: `https://tuyensinh.vgu.edu.vn/hocbong` and `https://vgu.edu.vn/documents/48694/12962566/20260320_213_QD-DHVD_Ve+viec+ban+hanh+Quy+dinh+ve+hoc+bong+tai+nang+cac+chuong+trinh+dao+tao+trinh+do+DH-VIE.pdf/260ef17b-a749-48ca-80e1-bb89a8c429db` (PDF pp. 9, 12)
- **Finding**: `tuyensinh.vgu.edu.vn/hocbong` (which carries the disclaimer `"Thông tin mang tính tham khảo, quy chế học bổng sẽ có thay đổi theo từng năm"`) reflects Decision 213's Method 5 score tiers (`27.01–30.00`, `26.01–27.00`, `24.00–26.00`) in §4, but still retains two differences relative to Decision 213/QĐ-ĐHVĐ: (1) §5 lists `Học bổng doanh nghiệp` (corporate scholarships) as incompatible with Talent Scholarships in the same year, whereas Decision 213 Art. 10(1) does not name corporate scholarships; and (2) §4 Year 2+ states `10%` for Type C (matching superseded Decision 53 Art. 8.2), whereas Decision 213 Art. 8.2 specifies `5%` for Type C.
- **Question for VGU (ASA & Marketing / Student Recruitment)**: Can VGU confirm whether corporate scholarships are still excluded from combining with Talent Scholarships under Decision 213 Art. 10, update `tuyensinh.vgu.edu.vn/hocbong` Year 2+ Type C quota from `10%` to `5%` to match Decision 213 Art. 8.2, and confirm any 2027 intake updates for Full Merit, DAAD Type 2, and WUS?

## Batch 05 — Regulations Part 1: Examinations, Decision 20 Student Support & Degree (`claude/verify-batch-05`)

### [Q-05.1] `cse_075_award_title`, `cse_171_degree_recognition_guide` — Inconsistent CSE Degree Title Wording Across VGU Webpages vs. Decision 40
- **Issue type**: `scope_clarification`
- **Claim**: `[cse_degree_title_bsc]` The CSE undergraduate degree award title is `"Bachelor of Science in Computer Science"`.
- **Checked URL(s)**: `https://vgu.edu.vn/en/study-programs/bachelor/cs`, `https://vgu.edu.vn/en/study-programs/bachelor/cs/program-structure`, `https://tuyensinh.vgu.edu.vn/en/chuong-trinh-dai-hoc/khoa-hoc-may-tinh`, and `https://vgu.edu.vn/documents/10192/2362585/CSE_Specific+Examination+Regulation_Annex+A+and+B_EN.pdf/a9a6e46d-8857-4f42-946f-4e4cdd816833` (Decision 40/QĐ-ĐHVĐ Art. 10(1), PDF p. 7)
- **Finding**: `https://vgu.edu.vn/en/study-programs/bachelor/cs` lists `"Bachelor of Science (B.Sc.)"` under `Degree recognition` and `"Bachelor of Computer Science"` under `2. WHAT YOU GET AFTER THE PROGRAM` (and `tuyensinh.vgu.edu.vn/en/chuong-trinh-dai-hoc/khoa-hoc-may-tinh` also writes `"Bachelor of Computer Science"`), whereas `https://vgu.edu.vn/en/study-programs/bachelor/cs/program-structure` and Decision 40/QĐ-ĐHVĐ Art. 10(1) specify the official title `"Bachelor of Science in Computer Science"`.
- **Question for VGU (Academic and Student Affairs Department — ASA & Faculty of Engineering)**: Can VGU standardize the degree wording on `vgu.edu.vn/en/study-programs/bachelor/cs` and `tuyensinh.vgu.edu.vn/en/chuong-trinh-dai-hoc/khoa-hoc-may-tinh` (`"Bachelor of Computer Science"` / `"Bachelor of Science (B.Sc.)"`) to `"Bachelor of Science in Computer Science"` to match Decision 40/QĐ-ĐHVĐ Art. 10(1)?

### [Q-05.2] `cse_076_automatic_double`, `cse_077_exchange_degree`, `cse_171_degree_recognition_guide` — Unpublished Cohort Double-Degree Agreement Requirements with Frankfurt UAS
- **Issue type**: `scope_clarification`
- **Claim**: `[cse_double_degree_pathway]`, `[double_degree_requires_cohort_agreement]` CSE double-degree pathway with Frankfurt UAS requires checking cohort agreement, coursework, and thesis requirements (exchange alone does not guarantee a German degree).
- **Checked URL(s)**: `https://tuyensinh.vgu.edu.vn/`, `https://vgu.edu.vn/en/study-programs/bachelor/cs`, `https://www.frankfurt-university.de/en/start/international-office/partners-and-networks/io-partner-universities/faculty-2-overseas-partner-universities`, and `https://vgu.edu.vn/documents/10192/2362585/CSE_Specific+Examination+Regulation_Annex+A+and+B_EN.pdf/a9a6e46d-8857-4f42-946f-4e4cdd816833` (Decision 40 Art. 10)
- **Finding**: `vgu.edu.vn/en/study-programs/bachelor/cs` states that Frankfurt UAS awards `"Bachelor of Science (B.Sc.)"` after passing the Bachelor's examination and `tuyensinh.vgu.edu.vn/` highlights a 2019 CSE double-degree graduate testimonial, while Frankfurt UAS's Faculty 2 partner directory lists VGU only as an exchange partner (`"Particularly suitable for Computer Science (Bachelor’s)"`) without a double-degree note and Decision 40 Art. 10 covers only `"The Bachelor's Degree of VGU"`. Cohort-specific double-degree eligibility rules, GPA/credit minimums, and Germany-semester/thesis conditions are not published online.
- **Question for VGU (CSE Program Coordinator & International Office — ASA)**: Can VGU publish the current cohort-specific eligibility criteria, GPA/language thresholds, and Frankfurt UAS double-degree agreement requirements for CSE students?

### [Q-05.3] `cse_179_graduation_clearance_checklist`, `cse_152_graduation_requirements` — Minor Typo in Decision 40 Art. 8(5)(c) & Regulation Currency for 2026/2027 Cohorts
- **Issue type**: `scope_clarification`
- **Claim**: `[cse_thesis_submission_package]` Final thesis submission package includes 1 electronic copy to the study program office and library; Decision 20/QĐ-ĐHVĐ (21/01/2022) and Decision 40/QĐ-ĐHVĐ (22/02/2022, Intake 2021 onwards) govern current cohorts.
- **Checked URL(s)**: `https://vgu.edu.vn/documents/10192/2362585/CSE_Specific+Examination+Regulation_Annex+A+and+B_EN.pdf/a9a6e46d-8857-4f42-946f-4e4cdd816833` (PDF p. 7, Art. 8(5)(c)) and `https://vgu.edu.vn/documents/10192/2374087/20220121_20_QD_DHVD_General+Examination+Regulation+for+Bachelor+and+Master+programs_EN.pdf/c7c17235-bf48-48c1-9125-71e2e3e4eb12` (PDF p. 21, Art. 24(1)(c))
- **Finding**: Decision 40/QĐ-ĐHVĐ Art. 8(5)(c) prints `"One electrical copy of the final thesis to the study program and the library"` whereas Decision 20/QĐ-ĐHVĐ Art. 24(1)(c) states `"One electronic copy of the final thesis to their program office and the Library"`. Also, `vgu.edu.vn/en/study-programs/bachelor/cs/program-structure` lists `2024` IC Design branch electives alongside the 2022 Decision 40 PDF.
- **Question for VGU (ASA & Faculty of Engineering)**: Can VGU confirm that `"electrical copy"` in Decision 40 Art. 8(5)(c) means `"electronic copy"` per Decision 20 Art. 24(1)(c), and confirm whether Decision 20/QĐ-ĐHVĐ (2022) and Decision 40/QĐ-ĐHVĐ (2022) remain the latest active examination regulations for 2026–2027 CSE cohorts?

## Batch 06 — Regulations Part 2: Foundation Year (`claude/verify-batch-06`)

### [Q-06.1] `cse_040_deadline`, `cse_039_completion_credits` — Blank Decision Number/Date & Internal August IELTS Deadline Discrepancy in LCFY Regulation (`August 31st` vs. `15th August`)
- **Issue type**: `scope_clarification`
- **Claim**: `[fy_ielts_deadline_cohort_dependent]` The 2024 LCFY Regulation states differing August dates and allows adjustments, so students must confirm their cohort's IELTS submission deadline with LCFY.
- **Checked URL(s)**: `https://vgu.edu.vn/documents/10192/8332876/LCFY%2BRegulation_EN.pdf/4156e77c-ca99-477f-8dcc-d11e139d1dfc` (PDF pp. 1, 2, 6)
- **Finding**: On PDF p. 1, the published Foundation Year Regulations PDF displays an unfilled promulgation header: `(Promulgated in conjunction with Decision No. /QĐ-ĐHVĐ dated 2024 by the President of the Vietnamese-German University)`. Internally, Art. 1.1 (PDF p. 2) states students should achieve IELTS 6.0 `"before August 31st of the year in which they intend to commence their Bachelor studies"`, whereas Art. 3.6 (PDF p. 6) requires submitting official evidence `"before 15th August of the year in which s/he intends to commence his/her bachelor studies (the deadline for IELTS certificate submission may be adjusted according to the actual circumstance of each year and each study program"`.
- **Question for VGU (Language Center and Foundation Year — LCFY & ASA)**: Can VGU publish the signed Decision number and promulgation date for the current Foundation Year Regulations, clarify whether the default IELTS 6.0 submission deadline is August 15 or August 31 (or cohort-specific), and confirm whether the 2024 LCFY Regulation remains in force unchanged for 2026–2027 cohorts?

### [Q-06.2] `cse_034_german`, `cse_035_presentation`, `cse_036_writing`, `cse_038_placement` — Typo in LCFY Art. 3.4.3 & Exact 2026–2027 CSE Foundation Year Course Plan
- **Issue type**: `scope_clarification`
- **Claim**: Foundation Year course list (`60SCI025`, `60SCI026`, `60GER001`, `60EAP004`), German/English rules, and Foundation Year exam resit rules.
- **Checked URL(s)**: `https://vgu.edu.vn/documents/10192/8332876/LCFY%2BRegulation_EN.pdf/4156e77c-ca99-477f-8dcc-d11e139d1dfc` (PDF p. 5 Art. 3.4.3, Annex 1 pp. 14–19), `https://vgu.edu.vn/en/frequently-asked-questions-faqs-` (Q6), and `https://moodle.vgu.edu.vn/course/index.php?categoryid=270`
- **Finding**: LCFY Regulation Art. 3.4.3 (PDF p. 5) prints `"A student is not permitted to resist any exam that s/he has already passed"` (a typographical error for `"resit"`, as correctly printed in `vgu.edu.vn/en/frequently-asked-questions-faqs-` Q6). Additionally, neither the LCFY Regulation nor `vgu.edu.vn` publishes a cohort-specific CSE Foundation Year curriculum table (course codes such as `60SCI025`, `60SCI026`, `60GER001`, and `60EAP004` are verified only via Moodle Category 270 listings).
- **Question for VGU (LCFY & CSE Program Coordinator)**: Can VGU confirm the official 2026–2027 CSE Foundation Year course list/study plan and correct `"resist"` to `"resit"` in LCFY Regulation Art. 3.4.3?

## Batch 07 — Regulations Part 3: Internship, Library & Dormitory/Fee Regulations (`claude/verify-batch-07`)

### [Q-07.1] `cse_086_duration`, `cse_087_thesis_duration`, `cse_170_internship_thesis_guide` — Internship & Thesis Duration Discrepancy Across Decision 40 vs. Program Structure Page (`3 months` vs. `14 weeks` / `9 weeks`)
- **Issue type**: `scope_clarification`
- **Claim**: `[cse_exam_086_duration]`, `[cse_overview_086_duration]`, `[cse_exam_087_duration]`, `[cse_overview_087_duration]` CSE internship and Bachelor's thesis durations (`3 months` in Decision 40 Arts. 6.1 & 8.1 vs. `14 weeks` practical training / `9 weeks` thesis on `program-structure`).
- **Checked URL(s)**: `https://vgu.edu.vn/documents/10192/2362585/CSE_Specific+Examination+Regulation_Annex+A+and+B_EN.pdf/a9a6e46d-8857-4f42-946f-4e4cdd816833` (PDF p. 6, Arts. 6.1 & 8.1) and `https://vgu.edu.vn/en/study-programs/bachelor/cs/program-structure`
- **Finding**: Decision 40/QĐ-ĐHVĐ (22/02/2022, Intake 2021 onwards) specifies `"a compulsory internship of 3 months"` (Art. 6.1) and `"3 months to complete the work and submit their theses"` (Art. 8.1), whereas `vgu.edu.vn/en/study-programs/bachelor/cs/program-structure` describes `"14 weeks Practical Training Phase"` and `"9 weeks Bachelor Thesis"`. Additionally, `tuyensinh.vgu.edu.vn/en/chuong-trinh-dai-hoc/khoa-hoc-may-tinh` labels the three components `"Projects, Internships, and the Graduation Thesis"` rather than `"Project, Practical Training Phase, and Bachelor Thesis"`.
- **Question for VGU (CSE Program Coordinator & ASA)**: Which internship and thesis duration is binding for current 2026–2027 CSE cohorts (`3 months` per Decision 40 vs. `14 weeks` internship / `9 weeks` thesis on `program-structure`), and can VGU align the program webpage with Decision 40?

### [Q-07.2] `cse_161_library_hours` — Conflicting Library Closing Hours Across Official VGU Library Pages (`18:00` vs. `17:00` Saturday; `22:00` vs. `23:00` Top Banner)
- **Issue type**: `contradicted` (conflicting sources)
- **Claim**: `[library_hours_regulations]`, `[library_hours_faq_weekend]` VGU Library opening hours on weekdays and Saturday.
- **Checked URL(s)**: `https://library.vgu.edu.vn/regulations/` and `https://library.vgu.edu.vn/faq/`
- **Finding**: `https://library.vgu.edu.vn/regulations/` lists `"Mondays – Fridays: 8:30 am – 10:00 pm; Saturdays: 9:00 am – 6:00 pm"` (`08:30–22:00` Mon–Fri, `09:00–18:00` Sat), whereas `https://library.vgu.edu.vn/faq/` lists `"Saturday from 9:00 am to 5:00pm, closed on Sunday"` and `"Monday to Friday, from 8.30 am to 22.00 pm"` (`09:00–17:00` Sat). Meanwhile, the site-wide top header banner on both pages displays `"08:30 - 23:00"`.
- **Question for VGU (Library – Information Center)**: Which Library opening schedule is currently authoritative (Saturday closing at `17:00` vs. `18:00`, and weekday closing at `22:00` vs. `23:00`), and can VGU reconcile `/regulations/`, `/faq/`, and the site header banner?

### [Q-07.3] `cse_180_student_id_card_replacement` — 2026–2027 Currency of Student ID Card Replacement Fees (`100,000` / `50,000 VND`)
- **Issue type**: `scope_clarification`
- **Claim**: `[student_id_card_replacement_fee]` Under Notice 20/TB-ĐHVĐ in the 2024–2025 service fee schedule, student card replacement fees are `100,000 VND/card` and `50,000 VND/strap` via ASA Room 218.
- **Checked URL(s)**: `https://vgu.edu.vn/documents/10180/9465825/Regulations%2Bon%2Bservice%2Bfees%2Bfor%2BDormitories%2C%20Sports%2BAreas%2Band%2BGuest%2BHouses%2Bapplicable/75cbde9a-b60c-47be-b5a3-a1fabf121fcf#page=4` (actual PDF p. 6, §2.4) and `https://vgu.edu.vn/documents/48694/9103129/20260619_508_QD-DHVD_Ve+viec+quy+dinh+cac+khoan+thu+muc+thu+va+cac+loai+phi+tai+KTX%2C%20Khu+the+thao+ap+dung+trong+nam+2026-2027.pdf/a024f993-c12d-42da-baef-a635d472de9c` (Decision 508/QĐ-ĐHVĐ)
- **Finding**: Decision 141/QĐ-ĐHVĐ-BQLKTX (2024–2025, PDF p. 6 §2.4, citing Notice 20/TB-ĐHVĐ of 16/12/2022) lists `100,000 VND/card` and `50,000 VND/strap`, whereas Decision 508/QĐ-ĐHVĐ (19/06/2026, effective 2026–2027, which replaces prior Dormitory/Sports fee regulations) omits the Student ID Card Replacement Fee section altogether. Additionally, the KB URL fragment `#page=4` points to PDF p. 4 (dorm rates) whereas §2.4 is on PDF p. 6.
- **Question for VGU (Academic and Student Affairs Department — ASA)**: Do the Student ID Card (`100,000 VND`) and Card Strap (`50,000 VND`) replacement fees under Notice 20/TB-ĐHVĐ remain unchanged for 2026–2027?

## Batch 08 — Program Overview & Specializations (`claude/verify-batch-08`)

### [Q-08.1] `cse_144_program_partners_overview`, `cse_153_faq_summary` — Partner University List Scope, `"Computer Engineering"` Typo, & Missing `180 ECTS` on `/en/study-programs/bachelor/cs`
- **Issue type**: `scope_clarification`
- **Claim**: `[cse_three_german_partners]` CSE is offered in cooperation with Frankfurt UAS, Cologne UAS (TH Köln), and Bonn-Rhein-Sieg UAS; `[cse_specialization_ects]` six specialization semesters carry 180 ECTS.
- **Checked URL(s)**: `https://tuyensinh.vgu.edu.vn/en/chuong-trinh-dai-hoc/khoa-hoc-may-tinh`, `https://vgu.edu.vn/en/study-programs/bachelor/cs`, and `https://vgu.edu.vn/en/study-programs/bachelor/cs/program-structure`
- **Finding**: `tuyensinh.vgu.edu.vn/en/chuong-trinh-dai-hoc/khoa-hoc-may-tinh` lists three German partners (`Frankfurt University of Applied Sciences, Cologne University of Applied Sciences, and Bonn-Rhein-Sieg University of Applied Sciences`) and has a typo `"Bachelor's program in Computer Engineering"` in Overview paragraph 3, whereas `vgu.edu.vn/en/study-programs/bachelor/cs` lists only `Fachhochschule Frankfurt am Main - University of Applied Sciences (FH FFM)` and omits the `180 ECTS` credit count (which is shown on `/cs/program-structure` with `"ETCs"` / `"ETCS"` typos).
- **Question for VGU (Marketing & Student Recruitment / Faculty of Engineering)**: Can VGU clarify the respective roles of Cologne UAS (TH Köln) and Bonn-Rhein-Sieg UAS versus Frankfurt UAS in CSE, correct `"Computer Engineering"` to `"Computer Science"` on the admissions page, and fix the `"ETCs"` / `"ETCS"` typos on `/en/study-programs/bachelor/cs/program-structure`?

### [Q-08.2] `cse_031_track_selection`, `cse_032_separate_degree` — Unconfirmed Elective Selection Deadline & IC Design Branch Degree Wording
- **Issue type**: `scope_clarification`
- **Claim**: `[cse_track_selection_timing_cohort]`, `[cse_ic_design_electives_no_separate_degree]` Focus-area/elective selection timing depends on cohort, and IC Design is listed as elective courses/major branch without confirming a separate degree.
- **Checked URL(s)**: `https://vgu.edu.vn/en/study-programs/bachelor/cs/program-structure` and `https://tuyensinh.vgu.edu.vn/en/chuong-trinh-dai-hoc/khoa-hoc-may-tinh`
- **Finding**: `vgu.edu.vn/en/study-programs/bachelor/cs/program-structure` lists `Compulsory Elective Modules (Semester 7, year 4)` and `IC Design major branch` elective courses (from September 2024), without publishing a cohort registration/selection deadline or specifying whether IC Design adds a transcript concentration note under `"Bachelor of Science in Computer Science"`.
- **Question for VGU (CSE Program Coordinator & ASA)**: When do CSE students formally select their focus-area/compulsory electives (including the IC Design branch), and is IC Design recorded as a specialization/concentration within `"Bachelor of Science in Computer Science"` rather than a separate degree?

## Batch 09 — Course Details & Curriculum: 2022 Module Handbook Part 1 (`claude/verify-batch-09`)

### [Q-09.1] `cse_008_math` — Foundation Year Math Naming & Cohort Placement (`Engineering Mathematics 1–2` vs. `60SCI001/002/003`)
- **Issue type**: `scope_clarification`
- **Claim**: `[lcfy_eng_math_2_probability]`, `[moodle_60sci003_listing]`, `[moodle_math_1]`, `[moodle_math_2]` Foundation Year materials list `60SCI001 Mathematics 1`, `60SCI002 Mathematics 2`, and `60SCI003 Applied Math for Computer Science` on Moodle, and `Engineering Mathematics 1–2` (including probability) in the LCFY Regulation.
- **Checked URL(s)**: `https://vgu.edu.vn/documents/10192/8332876/LCFY%2BRegulation_EN.pdf/4156e77c-ca99-477f-8dcc-d11e139d1dfc` (Annex 1 B, pp. 15–16) and `https://moodle.vgu.edu.vn/course/index.php?categoryid=270`
- **Finding**: LCFY Regulation Annex 1 B describes `Engineering Mathematics 1` (mathematical terminologies in English) and `Engineering Mathematics 2` (randomness and probability theory), whereas Moodle Category 270 (`LCFY / SCIENCE / 2026 / Winter 2026`) lists `60SCI001-Mathematics 1`, `60SCI002-Mathematics 2`, and `60SCI003-Applied Math for Computer Science`. Neither published source maps which specific Foundation Year math codes are compulsory for incoming CSE cohorts or whether `Engineering Mathematics 2` corresponds to `60SCI002` or `60SCI003`.
- **Question for VGU (LCFY & CSE Program Coordinator)**: Which Foundation Year math courses (`60SCI001`, `60SCI002`, `60SCI003` vs. `Engineering Mathematics 1–2`) are required for 2026–2027 CSE Foundation Year students, and how do the LCFY Regulation course titles map to the `60SCI` Moodle course codes?

### [Q-09.2] `cse_020_current_topics` — Unpublished Current Semester Topic Outline for `61CSE325 Current Topics in Computer Science`
- **Issue type**: `scope_clarification`
- **Claim**: `[cse_current_topics_variable]` Current Topics in Computer Science (`61CSE325`) changes from year to year depending on lecturers; students must check the current outline for the active topic.
- **Checked URL(s)**: `https://vgu.edu.vn/documents/10192/2362585/20220222_40_Q%C4%90_%C4%90HV%C4%90_CSE_Module%2BHandbook.pdf/e1b81768-87ee-471a-ba4f-509b8219d2fa` (pp. 80–81)
- **Finding**: In the 2022 CSE Module Handbook (Decision 40/QĐ-ĐHVĐ, pp. 80–81), `61CSE325 Current Topics in Computer Science` leaves topics open (`new research and application topics`, `Lecturer hand out and documents`) rather than fixing a static syllabus, and `vgu.edu.vn/en/study-programs/bachelor/cs/program-structure` lists `Hardware Description Languages & Verification` as a 2024 Current Topics elective for the IC Design branch, while non-IC-Design semester topic outlines are distributed internally rather than published on the public website.
- **Question for VGU (CSE Program Coordinator)**: Where can prospective and current CSE students access the current academic year's topic outline(s) for `61CSE325 Current Topics in Computer Science` outside Moodle course enrollment?
