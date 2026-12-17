# Manual Source Renewal Checklist

**Purpose:** Turnkey human-verification checklist for all **14** remaining `manual_pdf` and `manual_render` URLs tracked in `data/eval/reports/manual_source_checks.json` (`13` critical + `1` non-critical).  
**Promotion Note:** `Decision 20` and `Decision 40` were promoted to automated `accessible` anchor monitoring in `data/eval/source_anchors.json` and removed from `manual_source_checks.json` (`16 -> 14` reviews; `15 -> 13` critical).

## Summary by Category & Expiry

| Category | Count | Expires `2026-12-29` | Expires `2026-12-30` |
|---|---:|---:|---:|
| Critical Scanned PDFs (`manual_pdf`) | 5 | 2 | 3 |
| Critical Liferay JS Pages (`manual_render`) | 8 | 5 | 3 |
| Non-Critical Scanned PDFs (`manual_pdf`) | 1 | 1 | 0 |
| **Total Remaining** | **14** | **8** | **6** |

> **Renewal Rule (`check_release.py`):** A manual review is valid only when:
> 1. Top-level `"workbook_sha256"` matches the current SHA-256 of `data/curated/knowledge_base_v4.xlsx`.
> 2. Each entry's `"audit_sha256"` matches `sha256` in `data/eval/reports/source_audit.json` (`http_status == 200`, `changed == false`).
> 3. `"verified_on"` <= `today` <= `"expires_on"` <= `"verified_on" + 30 days`.
> 4. Every critical `group_id` citing the URL has a check entry with non-empty `"locator"` and `"finding"`.
> 5. `"reviewer"` and `"review_method"` are non-empty and reflect actual human visual/rendered inspection (never forged).

---

## Part A — Critical Scanned PDFs (`5` URLs)

### 1. Notice `07/TB-ĐHVĐ` (2025 Admissions & Tuition Notice, `#page=5`)
- **URL:** `https://vgu.edu.vn/documents/14921/10674296/TB%20Ve%20viec%20tuyen%20sinh%20dai%20hoc%20chinh%20quy%20nam%202025-VN_up%20moi1.pdf/741dbace-1995-4e77-8b38-10097dbf73e4#page=5`
- **Criticality:** Critical (`1` critical group)
- **Current `expires_on`:** `2026-12-30`
- **Current `audit_sha256`:** `3f4a108fe4ceb30afccfceacbe3b1ce43db505079f99e1d109fbd876f12927a2`
- **Affected `group_id`s:** `cse_157_tuition_2025`
- **Claims & Locators to Verify:**
  - `cse_157_tuition_2025` — **Locator:** `PDF page 5, fee table, CSE row` — Verify 2025 domestic (`42,600,000` VND/semester) and international (`63,900,000` VND/semester) CSE tuition amounts.
- **Copy-Paste JSON Template:**
```json
{
  "url": "https://vgu.edu.vn/documents/14921/10674296/TB%20Ve%20viec%20tuyen%20sinh%20dai%20hoc%20chinh%20quy%20nam%202025-VN_up%20moi1.pdf/741dbace-1995-4e77-8b38-10097dbf73e4#page=5",
  "audit_sha256": "<sha256-from-source_audit.json>",
  "reviewer": "<human-reviewer-name>",
  "review_method": "Visual inspection of the downloaded scanned notice",
  "corroborating_source": null,
  "verified_on": "<YYYY-MM-DD>",
  "expires_on": "<YYYY-MM-DD (<= verified_on + 30d)>",
  "checks": [
    {
      "group_id": "cse_157_tuition_2025",
      "locator": "PDF page 5, fee table, CSE row",
      "finding": "The 2025 domestic and international amounts are VND 42.6m and 63.9m per semester."
    }
  ]
}
```

### 2. Decision `53/QĐ-ĐHVĐ` (2025–26 Talent Scholarship Regulation, `#page=3`)
- **URL:** `https://vgu.edu.vn/documents/14921/10713048/20250212_53_QD-DHVD_Ve%2Bviec%2Bban%2Bhanh%2BQuy%2Bdinh%2Bve%2Bhoc%2Bbong%2Btai%2Bnang%2Bcac%2Bchuong%2Btrinh%2Bdao%2Btao%2Btrinh%2Bdo%2Bdai%2Bhoc_EN.pdf/c1aedc25-178e-4ef9-9eb3-74f216de5baf#page=3`
- **Criticality:** Critical (`1` critical group)
- **Current `expires_on`:** `2026-12-29`
- **Current `audit_sha256`:** `44650da6595d8732f729c21dd708483e41526aaf565c21a85df9010b594cd05d`
- **Affected `group_id`s:** `cse_147_scholarship_policy`
- **Claims & Locators to Verify:**
  - `cse_147_scholarship_policy` — **Locator:** `PDF pages 1 and 3, signature and Annex Article 2` — Verify Decision 53 applies from academic year 2025–26 and lists 100%, 50%, and 25% tuition categories.
- **Copy-Paste JSON Template:**
```json
{
  "url": "https://vgu.edu.vn/documents/14921/10713048/20250212_53_QD-DHVD_Ve%2Bviec%2Bban%2Bhanh%2BQuy%2Bdinh%2Bve%2Bhoc%2Bbong%2Btai%2Bnang%2Bcac%2Bchuong%2Btrinh%2Bdao%2Btao%2Btrinh%2Bdo%2Bdai%2Bhoc_EN.pdf/c1aedc25-178e-4ef9-9eb3-74f216de5baf#page=3",
  "audit_sha256": "<sha256-from-source_audit.json>",
  "reviewer": "<human-reviewer-name>",
  "review_method": "Visual inspection of the downloaded signed decision and scanned regulation",
  "corroborating_source": null,
  "verified_on": "<YYYY-MM-DD>",
  "expires_on": "<YYYY-MM-DD (<= verified_on + 30d)>",
  "checks": [
    {
      "group_id": "cse_147_scholarship_policy",
      "locator": "PDF pages 1 and 3, signature and Annex Article 2",
      "finding": "Decision 53 applies from academic year 2025–26. Article 2 lists the 100, 50 and 25 percent tuition categories."
    }
  ]
}
```

### 3. Decision `213/QĐ-ĐHVĐ` (2026–27 Talent Scholarship Regulation)
- **URL:** `https://vgu.edu.vn/documents/48694/12962566/20260320_213_QD-DHVD_Ve+viec+ban+hanh+Quy+dinh+ve+hoc+bong+tai+nang+cac+chuong+trinh+dao+tao+trinh+do+DH-VIE.pdf/260ef17b-a749-48ca-80e1-bb89a8c429db`
- **Criticality:** Critical (`2` critical groups: `cse_147_scholarship_policy`, `cse_174_m4_sat_scholarship_tiers`)
- **Current `expires_on`:** `2026-12-29`
- **Current `audit_sha256`:** `79fea5aa4477351aa4e15de7ca2e13bf5bdddbdb159bf5ac3c232804538b69fb`
- **Affected `group_id`s:** `cse_147_scholarship_policy`, `cse_174_m4_sat_scholarship_tiers` *(also referenced non-critically by `cse_181_exchange_daad_wus_funding`)*
- **Claims & Locators to Verify:**
  - `cse_147_scholarship_policy` — **Locator:** `PDF p. 1, promulgating Art. 2; p. 3, annex Art. 2.1–2.2` — Verify Decision 213 replaces Decision 53 from 2026–2027 and lists A/B/C awards of 100%, 50%, and 25%.
  - `cse_174_m4_sat_scholarship_tiers` — **Locator:** `PDF pp. 3, 5–7, 10, Annex Arts. 3, 6.1, 7.2, 9.2` — Verify M1/M4/M5 Type A/B/C score tiers (SAT, ACT, IBD, A-Level, WACE/SACE, Paper/Digital TestAS, GED, Int'l HS GPA, M5), 2-year certificate validity, Sem 2 retention GPA, and 4-year Full Merit route.
- **Copy-Paste JSON Template:**
```json
{
  "url": "https://vgu.edu.vn/documents/48694/12962566/20260320_213_QD-DHVD_Ve+viec+ban+hanh+Quy+dinh+ve+hoc+bong+tai+nang+cac+chuong+trinh+dao+tao+trinh+do+DH-VIE.pdf/260ef17b-a749-48ca-80e1-bb89a8c429db",
  "audit_sha256": "<sha256-from-source_audit.json>",
  "reviewer": "<human-reviewer-name>",
  "review_method": "Visual inspection of signed PDF rendered from the official file",
  "corroborating_source": "https://vgu.edu.vn/vi/academic-regulations",
  "verified_on": "<YYYY-MM-DD>",
  "expires_on": "<YYYY-MM-DD (<= verified_on + 30d)>",
  "checks": [
    {
      "group_id": "cse_147_scholarship_policy",
      "locator": "PDF p. 1, promulgating Art. 2; p. 3, annex Art. 2.1–2.2",
      "finding": "Decision 213 replaces Decision 53 from 2026–2027. The annex lists A/B/C awards of 100%, 50%, and 25% with eligibility by admission route."
    },
    {
      "group_id": "cse_174_m4_sat_scholarship_tiers",
      "locator": "PDF pp. 3, 5–7, 10, Annex Arts. 3, 6.1, 7.2, 9.2",
      "finding": "Decision 213 Annex Arts. 3, 6–7, 9 visually confirm M1/M4/M5 Type A/B/C tiers, 2-year validity, Sem 2 retention, and 4-year Full Merit route."
    }
  ]
}
```

### 4. Finance Notice — Middle & Lower-Middle Income Countries List
- **URL:** `https://vgu.edu.vn/documents/14921/13564693/VN_ANNOUNCEMENT_The+list+of+middle+and+lower-middle+income+countries.pdf/08c708b9-614e-469b-83b2-e76d1398ed63`
- **Criticality:** Critical (`2` critical groups)
- **Current `expires_on`:** `2026-12-30`
- **Current `audit_sha256`:** `3a0499a69ff6445b6dc43a19b19beba76a6f4b7661273b9223df4263de872052`
- **Affected `group_id`s:** `cse_058_international`, `cse_145_tuition_and_fees`
- **Claims & Locators to Verify:**
  - `cse_058_international` — **Locator:** `PDF p. 1, scope paragraph and country list` — Verify the 11 June 2026 Finance notice grants Vietnamese tuition rate to students from listed countries from semester 1 of 2026–2027.
  - `cse_145_tuition_and_fees` — **Locator:** `PDF p. 1, scope paragraph and country list` — Verify same scope and country list.
- **Copy-Paste JSON Template:**
```json
{
  "url": "https://vgu.edu.vn/documents/14921/13564693/VN_ANNOUNCEMENT_The+list+of+middle+and+lower-middle+income+countries.pdf/08c708b9-614e-469b-83b2-e76d1398ed63",
  "audit_sha256": "<sha256-from-source_audit.json>",
  "reviewer": "<human-reviewer-name>",
  "review_method": "Visual inspection of signed PDF rendered from the official file",
  "corroborating_source": "https://vgu.edu.vn/vi/academic-regulations",
  "verified_on": "<YYYY-MM-DD>",
  "expires_on": "<YYYY-MM-DD (<= verified_on + 30d)>",
  "checks": [
    {
      "group_id": "cse_058_international",
      "locator": "PDF p. 1, scope paragraph and country list",
      "finding": "The 11 June 2026 Finance notice grants the Vietnamese tuition rate to students from its listed countries from semester 1 of academic year 2026–2027."
    },
    {
      "group_id": "cse_145_tuition_and_fees",
      "locator": "PDF p. 1, scope paragraph and country list",
      "finding": "The 11 June 2026 Finance notice grants the Vietnamese tuition rate to students from its listed countries from semester 1 of academic year 2026–2027."
    }
  ]
}
```

### 5. Decision `239` / `QUY CHE HP_VN.pdf` (Tuition Fee Regulation & Appendices)
- **URL:** `https://vgu.edu.vn/documents/14921/13564693/QUY+CHE+HP_VN.pdf/32d3d283-0872-4359-87d1-fe05ed2c092f`
- **Criticality:** Critical (`12` critical groups)
- **Current `expires_on`:** `2026-12-30`
- **Current `audit_sha256`:** `4568749121f3c241fdd09714756ccce1637c0256d056fe0489b49e092414f1a0`
- **Affected `group_id`s:** `cse_057_domestic`, `cse_058_international`, `cse_059_fixed`, `cse_060_annual`, `cse_061_full_program`, `cse_062_partner_fee`, `cse_117_delay_eligibility`, `cse_118_delay_documents`, `cse_120_delay_timeline`, `cse_145_tuition_and_fees`, `cse_157_tuition_2025`, `cse_158_tuition_payment_frequency`
- **Claims & Locators to Verify:**
  - `cse_057_domestic` — **Locator:** `PDF p. 12, Appendix 1, intake 2026 CSE row` — Domestic CSE tuition `43,700,000` VND/semester.
  - `cse_058_international` — **Locator:** `PDF pp. 10, 12, Art. 9 and Appendix 1` — Default international rate `65,550,000` VND and exception categories.
  - `cse_059_fixed` — **Locator:** `PDF pp. 5, 11–12, Arts. 3.1, 11.1 and Appendix 1` — Semester billing and fixed tuition through standard cohort duration; separate CSE 2025 cohort row.
  - `cse_060_annual` — **Locator:** `PDF pp. 4, 12, Art. 2.1 and Appendix 1` — Two semesters at `43,700,000` VND = `87,400,000` VND before other fees.
  - `cse_061_full_program` — **Locator:** `PDF pp. 4, 12, Art. 2.1 and Appendix 1` — Eight standard undergraduate semesters at `43,700,000` VND = `349,600,000` VND.
  - `cse_062_partner_fee` — **Locator:** `PDF pp. 5, 17, Art. 2.6 and Appendix 5` — Partner teaching fee `EUR 560`/student payable in VND.
  - `cse_117_delay_eligibility` — **Locator:** `PDF p. 10, Art. 10.4` — Eligibility for tuition delay; prior owed tuition paid in full.
  - `cse_118_delay_documents` — **Locator:** `PDF p. 10, Art. 10.4` — Payment plan covering all fees by semester end; coordinator comment then ASA and Finance.
  - `cse_120_delay_timeline` — **Locator:** `PDF p. 10, Art. 10.4` — Request at least 2 weeks before semester payment deadline.
  - `cse_145_tuition_and_fees` — **Locator:** `PDF pp. 10, 12, Art. 9 and Appendix 1` — 2026 CSE semester figures and international provisions.
  - `cse_157_tuition_2025` — **Locator:** `PDF p. 12, Appendix 1, CSE 2025 and 2026 rows` — Published rates for both intakes.
  - `cse_158_tuition_payment_frequency` — **Locator:** `PDF p. 10, Art. 10.1–2` — Semester billing; deadlines before Feb 28 (summer) and Aug 31 (winter).
- **Copy-Paste JSON Template:**
```json
{
  "url": "https://vgu.edu.vn/documents/14921/13564693/QUY+CHE+HP_VN.pdf/32d3d283-0872-4359-87d1-fe05ed2c092f",
  "audit_sha256": "<sha256-from-source_audit.json>",
  "reviewer": "<human-reviewer-name>",
  "review_method": "Visually inspected signed Decision 239, its table and amendment 718 from the official regulations directory.",
  "corroborating_source": "https://vgu.edu.vn/vi/academic-regulations",
  "verified_on": "<YYYY-MM-DD>",
  "expires_on": "<YYYY-MM-DD (<= verified_on + 30d)>",
  "checks": [
    {
      "group_id": "cse_057_domestic",
      "locator": "PDF p. 12, Appendix 1, intake 2026 CSE row",
      "finding": "Vietnamese-student tuition is VND 43,700,000 per semester."
    },
    {
      "group_id": "cse_058_international",
      "locator": "PDF pp. 10, 12, Art. 9 and Appendix 1",
      "finding": "Default rate VND 65,550,000, with listed-country, German exchange, official exchange and bilateral-agreement provisions."
    },
    {
      "group_id": "cse_059_fixed",
      "locator": "PDF pp. 5, 11–12, Arts. 3.1, 11.1 and Appendix 1",
      "finding": "Semester billing and fixed tuition through the standard cohort duration. The CSE 2025 cohort is listed separately."
    },
    {
      "group_id": "cse_060_annual",
      "locator": "PDF pp. 4, 12, Art. 2.1 and Appendix 1",
      "finding": "VND 43,700,000 per semester; two semesters yield VND 87,400,000 before other fees."
    },
    {
      "group_id": "cse_061_full_program",
      "locator": "PDF pp. 4, 12, Art. 2.1 and Appendix 1",
      "finding": "Eight standard undergraduate semesters at the listed domestic CSE rate yield VND 349,600,000."
    },
    {
      "group_id": "cse_062_partner_fee",
      "locator": "PDF pp. 5, 17, Art. 2.6 and Appendix 5",
      "finding": "The merged ECE/CSE Appendix 5 lists EUR 560 per student payable in VND at the exchange rate at payment."
    },
    {
      "group_id": "cse_117_delay_eligibility",
      "locator": "PDF p. 10, Art. 10.4",
      "finding": "Delays can be requested for difficulties. Previously owed tuition must have been paid in full for approval."
    },
    {
      "group_id": "cse_118_delay_documents",
      "locator": "PDF p. 10, Art. 10.4",
      "finding": "Payment plan must cover all fees by semester end, go to the coordinator for comment, then to ASA and Finance."
    },
    {
      "group_id": "cse_120_delay_timeline",
      "locator": "PDF p. 10, Art. 10.4",
      "finding": "The proposed delay must be requested at least two weeks before the semester payment deadline."
    },
    {
      "group_id": "cse_145_tuition_and_fees",
      "locator": "PDF pp. 10, 12, Art. 9 and Appendix 1",
      "finding": "Confirms the two 2026 CSE semester figures and the distinct international provisions."
    },
    {
      "group_id": "cse_157_tuition_2025",
      "locator": "PDF p. 12, Appendix 1, CSE 2025 and 2026 rows",
      "finding": "Confirms both published rates for each intake."
    },
    {
      "group_id": "cse_158_tuition_payment_frequency",
      "locator": "PDF p. 10, Art. 10.1–2",
      "finding": "Billed per semester. Pay before February 28 for summer and before August 31 for winter."
    }
  ]
}
```

---

## Part B — Critical Liferay JS Pages (`8` URLs)

### 6. Scholarships for Bachelor Programs Directory
- **URL:** `https://vgu.edu.vn/en/scholarships-for-bachelor-programs`
- **Criticality:** Critical (`1` critical group)
- **Current `expires_on`:** `2026-12-29`
- **Current `audit_sha256`:** `f4270827ffa87e009d8973b13be7ce2fd42a312596be177cf39d34a52c40c9f4`
- **Affected `group_id`s:** `cse_063_directory`
- **Claims & Locators to Verify:**
  - `cse_063_directory` — **Locator:** `Page heading, Scholarships for Bachelor Programs` — Confirm rendered page remains the active VGU bachelor scholarship directory.
- **Copy-Paste JSON Template:**
```json
{
  "url": "https://vgu.edu.vn/en/scholarships-for-bachelor-programs",
  "audit_sha256": "<sha256-from-source_audit.json>",
  "reviewer": "<human-reviewer-name>",
  "review_method": "Inspection of rendered official Liferay page",
  "corroborating_source": null,
  "verified_on": "<YYYY-MM-DD>",
  "expires_on": "<YYYY-MM-DD (<= verified_on + 30d)>",
  "checks": [
    {
      "group_id": "cse_063_directory",
      "locator": "Page heading, Scholarships for Bachelor Programs",
      "finding": "This is the VGU bachelor scholarship directory, as linked in the answer."
    }
  ]
}
```

### 7. Bachelor Program in Computer Science Page
- **URL:** `https://vgu.edu.vn/en/study-programs/bachelor/cs`
- **Criticality:** Critical (`2` critical groups, `11` total groups)
- **Current `expires_on`:** `2026-12-29`
- **Current `audit_sha256`:** `25e453393d54451e6673553bea527b161d9d12c381a558e4a0bacd32057fdbca`
- **Affected `group_id`s (critical in bold):** **`cse_075_award_title`**, **`cse_077_exchange_degree`**, `cse_031_track_selection`, `cse_073_gpa`, `cse_095_academic_contact`, `cse_099_missed_classes`, `cse_149_dormitory_and_campus`, `cse_153_faq_summary`, `cse_154_faq_english_instruction`, `cse_168_contacts_routing_guide`, `cse_171_degree_recognition_guide`
- **Claims & Locators to Verify:**
  - `cse_075_award_title` — **Locator:** `Programme degree paragraph and applicable CSE regulation, Article 10` — B.Sc. award / Bachelor of Science in Computer Science title.
  - `cse_077_exchange_degree` — **Locator:** `Programme degree paragraph, requirement to pass the Bachelor examination` — Successful completion required; no automatic entitlement from exchange.
  - `cse_171_degree_recognition_guide` — **Locator:** `Programme degree award paragraph and contact section` — Degree title and Frankfurt UAS double-degree / recognition conditions.
- **Copy-Paste JSON Template:**
```json
{
  "url": "https://vgu.edu.vn/en/study-programs/bachelor/cs",
  "audit_sha256": "<sha256-from-source_audit.json>",
  "reviewer": "<human-reviewer-name>",
  "review_method": "Inspection of rendered official Liferay page and the CSE-specific regulation",
  "corroborating_source": "https://vgu.edu.vn/documents/10192/2362585/CSE%2BSpecific%2BExam%2BRegulation-Annexes%2BA-B.pdf/18585d97-0158-435f-957f-90e4ea0325a3",
  "verified_on": "<YYYY-MM-DD>",
  "expires_on": "<YYYY-MM-DD (<= verified_on + 30d)>",
  "checks": [
    {
      "group_id": "cse_075_award_title",
      "locator": "Programme degree paragraph and applicable CSE regulation, Article 10",
      "finding": "The programme page gives the B.Sc. award. Article 10 gives the exact title Bachelor of Science in Computer Science."
    },
    {
      "group_id": "cse_077_exchange_degree",
      "locator": "Programme degree paragraph, requirement to pass the Bachelor examination",
      "finding": "The degree description requires successful completion. It gives no automatic entitlement from participating in an exchange."
    },
    {
      "group_id": "cse_171_degree_recognition_guide",
      "locator": "Programme degree award paragraph and contact section",
      "finding": "Guide synthesizes Bachelor of Science in Computer Science title and Frankfurt UAS double-degree / recognition conditions."
    }
  ]
}
```

### 8. VGU Frequently Asked Questions (FAQs)
- **URL:** `https://vgu.edu.vn/en/frequently-asked-questions-faqs-`
- **Criticality:** Critical (`1` critical group)
- **Current `expires_on`:** `2026-12-29`
- **Current `audit_sha256`:** `82d6f1ec9a64822b77ec6b713078cccf29922dd34d10bda711509b13d950c745`
- **Affected `group_id`s:** `cse_037_phases`
- **Claims & Locators to Verify:**
  - `cse_037_phases` — **Locator:** `Foundation Year organization question; programme structure phase schedule` — Two semesters, four phases, eight weeks per phase.
- **Copy-Paste JSON Template:**
```json
{
  "url": "https://vgu.edu.vn/en/frequently-asked-questions-faqs-",
  "audit_sha256": "<sha256-from-source_audit.json>",
  "reviewer": "<human-reviewer-name>",
  "review_method": "Inspection of the rendered FAQ and cross-check with the official Foundation Year structure",
  "corroborating_source": "https://vgu.edu.vn/en/study-programs/bachelor/fy/program-structure",
  "verified_on": "<YYYY-MM-DD>",
  "expires_on": "<YYYY-MM-DD (<= verified_on + 30d)>",
  "checks": [
    {
      "group_id": "cse_037_phases",
      "locator": "Foundation Year organization question; programme structure phase schedule",
      "finding": "The published structure identifies two semesters and four phases. The programme structure explicitly gives eight weeks per phase."
    }
  ]
}
```

### 9. Foundation Year — Other Services (IELTS Registration)
- **URL:** `https://vgu.edu.vn/en/study-programs/bachelor/fy/other-services`
- **Criticality:** Critical (`1` critical group)
- **Current `expires_on`:** `2026-12-29`
- **Current `audit_sha256`:** `c43f6068e25e1f46d6eed81179207ac56281af93e5f68dd7b1cbe8079afdd901`
- **Affected `group_id`s:** `cse_097_ielts_registration`
- **Claims & Locators to Verify:**
  - `cse_097_ielts_registration` — **Locator:** `IELTS test centre, registration options and email` — Lists `fy@vgu.edu.vn` for IELTS registration inquiries.
- **Copy-Paste JSON Template:**
```json
{
  "url": "https://vgu.edu.vn/en/study-programs/bachelor/fy/other-services",
  "audit_sha256": "<sha256-from-source_audit.json>",
  "reviewer": "<human-reviewer-name>",
  "review_method": "Inspection of the rendered language centre page",
  "corroborating_source": null,
  "verified_on": "<YYYY-MM-DD>",
  "expires_on": "<YYYY-MM-DD (<= verified_on + 30d)>",
  "checks": [
    {
      "group_id": "cse_097_ielts_registration",
      "locator": "IELTS test centre, registration options and email",
      "finding": "The centre lists fy@vgu.edu.vn for IELTS registration enquiries. The answer directs the user to confirm dates and availability."
    }
  ]
}
```

### 10. Tuition & Fees for Bachelor Programs
- **URL:** `https://vgu.edu.vn/en/tuition-fees/for-bachelor-programs`
- **Criticality:** Critical (`6` critical groups)
- **Current `expires_on`:** `2026-12-30`
- **Current `audit_sha256`:** `d69ebf7a7efdb1e6eafab1fb9c5dd4a4d90e510eab575d0f90eb60d98da42f4b`
- **Affected `group_id`s:** `cse_057_domestic`, `cse_058_international`, `cse_060_annual`, `cse_061_full_program`, `cse_062_partner_fee`, `cse_145_tuition_and_fees`
- **Claims & Locators to Verify:**
  - `cse_057_domestic` — **Locator:** `2026 semester tuition table, Computer Science domestic column` — `43,700,000` VND/semester.
  - `cse_058_international` — **Locator:** `2026 semester tuition table, CSE international column and footnote` — `65,550,000` VND/semester and footnote exceptions.
  - `cse_060_annual` — **Locator:** `2026 semester tuition table, CSE domestic column` — 2 semesters = `87,400,000` VND.
  - `cse_061_full_program` — **Locator:** `2026 semester tuition table, CSE domestic column and standard study period` — 8 semesters = `349,600,000` VND.
  - `cse_062_partner_fee` — **Locator:** `2026 fee schedule section 4, partner teaching fees, joint ECE and CSE entry` — `EUR 560` per student payable in VND.
  - `cse_145_tuition_and_fees` — **Locator:** `2026 semester tuition table, CSE row and footnote` — Domestic/international rates and exception classes.
- **Copy-Paste JSON Template:**
```json
{
  "url": "https://vgu.edu.vn/en/tuition-fees/for-bachelor-programs",
  "audit_sha256": "<sha256-from-source_audit.json>",
  "reviewer": "<human-reviewer-name>",
  "review_method": "Inspection of the official rendered fee table and its English locale",
  "corroborating_source": "https://vgu.edu.vn/en/tuition-fees/for-bachelor-programs",
  "verified_on": "<YYYY-MM-DD>",
  "expires_on": "<YYYY-MM-DD (<= verified_on + 30d)>",
  "checks": [
    {
      "group_id": "cse_057_domestic",
      "locator": "2026 semester tuition table, Computer Science domestic column",
      "finding": "The domestic 2026 CSE tuition rate is VND 43,700,000 per semester."
    },
    {
      "group_id": "cse_058_international",
      "locator": "2026 semester tuition table, CSE international column and footnote",
      "finding": "The international rate is VND 65,550,000. The footnote lists exceptions for lower-middle- and low-income countries and German exchange partner universities."
    },
    {
      "group_id": "cse_060_annual",
      "locator": "2026 semester tuition table, CSE domestic column",
      "finding": "Two semesters at the listed domestic VND 43,700,000 rate yield the stated estimate of VND 87,400,000."
    },
    {
      "group_id": "cse_061_full_program",
      "locator": "2026 semester tuition table, CSE domestic column and standard study period",
      "finding": "Eight semesters at VND 43,700,000 yield the stated estimate of VND 349,600,000 before other charges."
    },
    {
      "group_id": "cse_062_partner_fee",
      "locator": "2026 fee schedule section 4, partner teaching fees, joint ECE and CSE entry",
      "finding": "The partner teaching fee is EUR 560 per student, payable in VND at the exchange rate at time of payment."
    },
    {
      "group_id": "cse_145_tuition_and_fees",
      "locator": "2026 semester tuition table, CSE row and footnote",
      "finding": "The schedule lists the domestic and international rates and the two classes of exceptions stated in the comparison."
    }
  ]
}
```

### 11. VGU Full Merit Scholarship for Intake 2026
- **URL:** `https://vgu.edu.vn/en/vgu-full-merit-scholarship-for-intake-2026`
- **Criticality:** Critical (`6` critical groups)
- **Current `expires_on`:** `2026-12-29`
- **Current `audit_sha256`:** `cee46b834fcc1b4aba0d1c51318633d2fe6e38bb5184336e50e9018fbb96253b`
- **Affected `group_id`s:** `cse_064_full_coverage`, `cse_065_english`, `cse_066_academic`, `cse_067_renewal`, `cse_068_contact`, `cse_147_scholarship_policy`
- **Claims & Locators to Verify:**
  - `cse_064_full_coverage` — **Locator:** `Announcement section 1, eligibility and scholarship coverage` — 100% tuition for 4-year program subject to renewal.
  - `cse_065_english` — **Locator:** `Announcement section 2(a), language criterion` — Valid English qualification equivalent to at least IELTS Academic `7.0`.
  - `cse_066_academic` — **Locator:** `Announcement section 2(b–d), academic routes` — 100% TestAS merit, qualifying competition prizes, and international qualifying tests.
  - `cse_067_renewal` — **Locator:** `Announcement section 3, renewal threshold` — CSE cumulative GPA `>= 8.70` (VN) or `< 1.70` (German).
  - `cse_068_contact` — **Locator:** `Announcement contact line, Student Affairs` — Student Affairs mailbox for questions.
  - `cse_147_scholarship_policy` — **Locator:** `Announcement sections 1–3, Full Merit and maintenance` — Academic route, language threshold, and Year 2+ maintenance.
- **Copy-Paste JSON Template:**
```json
{
  "url": "https://vgu.edu.vn/en/vgu-full-merit-scholarship-for-intake-2026",
  "audit_sha256": "<sha256-from-source_audit.json>",
  "reviewer": "<human-reviewer-name>",
  "review_method": "Inspection of the rendered 2026 Full Merit announcement",
  "corroborating_source": null,
  "verified_on": "<YYYY-MM-DD>",
  "expires_on": "<YYYY-MM-DD (<= verified_on + 30d)>",
  "checks": [
    {
      "group_id": "cse_064_full_coverage",
      "locator": "Announcement section 1, eligibility and scholarship coverage",
      "finding": "Eligible successful students receive 100 percent tuition for the four-year programme, subject to the renewal requirements."
    },
    {
      "group_id": "cse_065_english",
      "locator": "Announcement section 2(a), language criterion",
      "finding": "A valid English qualification equivalent to at least IELTS Academic 7.0 is required."
    },
    {
      "group_id": "cse_066_academic",
      "locator": "Announcement section 2(b–d), academic routes",
      "finding": "The site lists 100 percent TestAS merit, qualifying competition prizes, and international qualifying test results."
    },
    {
      "group_id": "cse_067_renewal",
      "locator": "Announcement section 3, renewal threshold",
      "finding": "For CSE the prior year cumulative thresholds are at least 8.70 on the Vietnamese scale or strictly better than 1.70 on the German scale."
    },
    {
      "group_id": "cse_068_contact",
      "locator": "Announcement contact line, Student Affairs",
      "finding": "The announcement identifies the Student Affairs mailbox for questions. Admissions details come from the separate admissions source."
    },
    {
      "group_id": "cse_147_scholarship_policy",
      "locator": "Announcement sections 1–3, Full Merit and maintenance",
      "finding": "The separate 2026 Full Merit award requires the academic route and language threshold, with maintenance requirements from year two."
    }
  ]
}
```

### 12. Gia hạn học phí (Tuition Payment Extension Instructions)
- **URL:** `https://vgu.edu.vn/vi/gia-han-hoc-phi`
- **Criticality:** Critical (`4` critical groups)
- **Current `expires_on`:** `2026-12-30`
- **Current `audit_sha256`:** `df5e77a79709428b482e85beeed4735e2fadb10484a9e734a2592b3e1b462a9c`
- **Affected `group_id`s:** `cse_117_delay_eligibility`, `cse_118_delay_documents`, `cse_119_delay_submission`, `cse_120_delay_timeline`
- **Claims & Locators to Verify:**
  - `cse_117_delay_eligibility` — **Locator:** `§3 Eligibility` — Current students with justified circumstances may apply and are assessed individually.
  - `cse_118_delay_documents` — **Locator:** `§2 How to apply` — Online form and email instructions.
  - `cse_119_delay_submission` — **Locator:** `§2 and contact footer` — Linked online form and `studentaffairs@vgu.edu.vn`.
  - `cse_120_delay_timeline` — **Locator:** `§4 Notes` — Register 2 weeks before deadline; ASA replies in 5–7 working days; late/invalid applications declined.
- **Copy-Paste JSON Template:**
```json
{
  "url": "https://vgu.edu.vn/vi/gia-han-hoc-phi",
  "audit_sha256": "<sha256-from-source_audit.json>",
  "reviewer": "<human-reviewer-name>",
  "review_method": "Visually reviewed the rendered Vietnamese instructions. Raw HTTP response still serves an unrendered template.",
  "corroborating_source": "https://vgu.edu.vn/documents/14921/13564693/QUY+CHE+HP_VN.pdf/32d3d283-0872-4359-87d1-fe05ed2c092f",
  "verified_on": "<YYYY-MM-DD>",
  "expires_on": "<YYYY-MM-DD (<= verified_on + 30d)>",
  "checks": [
    {
      "group_id": "cse_117_delay_eligibility",
      "locator": "§3 Eligibility",
      "finding": "Current students with justified circumstances may apply and are assessed individually."
    },
    {
      "group_id": "cse_118_delay_documents",
      "locator": "§2 How to apply",
      "finding": "Use the online form and follow form and email instructions. The public page does not state the former signature requirements."
    },
    {
      "group_id": "cse_119_delay_submission",
      "locator": "§2 and contact footer",
      "finding": "Submission is via the linked online form. ASA gives studentaffairs@vgu.edu.vn for questions. The current instructions do not list Room 218 or the old PDF mailbox."
    },
    {
      "group_id": "cse_120_delay_timeline",
      "locator": "§4 Notes",
      "finding": "Register two weeks before the deadline. ASA replies in 5–7 working days after a valid registration. It declines late or invalid applications."
    }
  ]
}
```

### 13. CSE Program Structure Page
- **URL:** `https://vgu.edu.vn/en/study-programs/bachelor/cs/program-structure`
- **Criticality:** Critical (`2` critical groups, `19` total groups)
- **Current `expires_on`:** `2026-12-30`
- **Current `audit_sha256`:** `484afe9090a7fe4d10ec00bef75762aac886b6ae786226da336da3aebe72b8bb`
- **Affected `group_id`s (critical in bold):** **`cse_086_duration`**, **`cse_087_thesis_duration`**, `cse_009_theory`, `cse_010_algorithms`, `cse_011_architecture`, `cse_015_security`, `cse_016_os`, `cse_017_realtime`, `cse_021_elective_list`, `cse_022_ic_date`, `cse_023_ic_modules`, `cse_024_handbook`, `cse_025_exact_schedule`, `cse_026_module_credits`, `cse_031_track_selection`, `cse_032_separate_degree`, `cse_156_faq_credit_transfer`, `cse_170_internship_thesis_guide`, `cse_171_degree_recognition_guide`
- **Claims & Locators to Verify:**
  - `cse_086_duration` — **Locator:** `Program Structure, third-year practical training and thesis description` — Phase duration in weeks on program overview.
  - `cse_087_thesis_duration` — **Locator:** `Program Structure, third-year practical training and thesis description` — Phase duration in weeks on program overview.
- **Copy-Paste JSON Template:**
```json
{
  "url": "https://vgu.edu.vn/en/study-programs/bachelor/cs/program-structure",
  "audit_sha256": "<sha256-from-source_audit.json>",
  "reviewer": "<human-reviewer-name>",
  "review_method": "Inspected the rendered VGU program page and confirmed its phase durations and the two linked signed decisions.",
  "corroborating_source": null,
  "verified_on": "<YYYY-MM-DD>",
  "expires_on": "<YYYY-MM-DD (<= verified_on + 30d)>",
  "checks": [
    {
      "group_id": "cse_086_duration",
      "locator": "Program Structure, third-year practical training and thesis description",
      "finding": "Published program overview describes the phase in weeks"
    },
    {
      "group_id": "cse_087_thesis_duration",
      "locator": "Program Structure, third-year practical training and thesis description",
      "finding": "Published program overview describes the phase in weeks"
    }
  ]
}
```

---

## Part C — Non-Critical Scanned PDF (`1` URL)

### 14. Decision `508/QĐ-ĐHVĐ` (2026–2027 Dormitory & Sports Area Fees)
- **URL:** `https://vgu.edu.vn/documents/48694/9103129/20260619_508_QD-DHVD_Ve+viec+quy+dinh+cac+khoan+thu+muc+thu+va+cac+loai+phi+tai+KTX%2C%20Khu+the+thao+ap+dung+trong+nam+2026-2027.pdf/a024f993-c12d-42da-baef-a635d472de9c`
- **Criticality:** Non-critical (`informational` / `standard` risk; `0` critical groups)
- **Current `expires_on`:** `2026-12-29`
- **Current `audit_sha256`:** `d1e81a0c971ebc6507985d9fcd78c01f9e7ba67258ffe44dc4deb9543fc9679d`
- **Affected `group_id`s:** `cse_098_dorm_cost`
- **Claims & Locators to Verify:**
  - `cse_098_dorm_cost` — **Locator:** `PDF pp. 1 and 3–4, Decision 508 and §§2.1–2.2` — Academic year 2026–2027 room rates (`1.2m` basic AC double, `1.0m` basic AC triple, `2.6m` service single, `1.4m` service double), 2-month deposit, excluded utilities, and separate §2.2 electricity/water/management/registration fees.
- **Copy-Paste JSON Template:**
```json
{
  "url": "https://vgu.edu.vn/documents/48694/9103129/20260619_508_QD-DHVD_Ve+viec+quy+dinh+cac+khoan+thu+muc+thu+va+cac+loai+phi+tai+KTX%2C%20Khu+the+thao+ap+dung+trong+nam+2026-2027.pdf/a024f993-c12d-42da-baef-a635d472de9c",
  "audit_sha256": "<sha256-from-source_audit.json>",
  "reviewer": "<human-reviewer-name>",
  "review_method": "Visual inspection of signed PDF rendered from the official file",
  "corroborating_source": "https://vgu.edu.vn/vi/academic-regulations",
  "verified_on": "<YYYY-MM-DD>",
  "expires_on": "<YYYY-MM-DD (<= verified_on + 30d)>",
  "checks": [
    {
      "group_id": "cse_098_dorm_cost",
      "locator": "PDF pp. 1 and 3–4, Decision 508 and §§2.1–2.2",
      "finding": "The signed decision applies in academic year 2026–2027. The VND/person/month table lists 1.2m and 1.0m for basic air-conditioned double and triple places, and 2.6m and 1.4m for service single and double places. Deposit is two months' rent and utilities and other services are excluded. Section 2.2 gives the separate electricity, water, management and temporary-residence registration fees."
    }
  ]
}
```
