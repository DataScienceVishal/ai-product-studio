# Spot-check: 20 claims (about 15 minutes)

This is the owner spot-check for Q-21 (option A). The studio's qa agent judged 114 claims from the L4 tender drafts (the T-229 L4 scored rerun) (`reviews/T-229-L4E2-sheet-qa.md`). You check 20 of them, so the results can say "owner spot-checked" instead of "agent-judged".

**For each row:** read the claim, then the evidence it cites. Ask: *does the evidence alone back every fact in the claim* (numbers, names, certificates, timescales, promises)? Then see whether you agree with the checker.

**The last three rows are different:** the draft says "[NEEDS FIRM INPUT: …]". The question there is: *is it right that the firm's evidence doesn't contain this, so asking the firm is correct?*

**How to answer:** reply in chat or on Telegram with `spot-check: agree all`, or list the rows you disagree with, e.g. `spot-check: disagree 31, 55`. A word on why helps but isn't needed.

Generated from `eval/results/L4/E2.review_sheet.csv` and `E2.review_sheet.qa.csv`; nothing here changes the results.

---

## Row 1 · checker says: supported ✅

**Claim** (draft S01-cleaning-civic-offices-conveniences:1.1):

> Out-of-hours fault reporting is provided through a duty manager line 24 hours a day. [E-17]

**Evidence it cites (E-17):**

> [E-17] (17-method-statement-cleaning.md #1) # Method statement: commercial cleaning
>
> **Document ref:** HF-MS-CLN-17 | **Version:** 4.2 | **Date:** 1 September 2026
>
> ## Scope
>
> Daily cleaning of offices, libraries, schools and communal areas; periodic deep cleans; washroom and kitchenette servicing; window cleaning to a height of 3 metres from the ground using water-fed poles.
>
> ## Method
>
> - **Colour-coded system:** red (washrooms floors), blue (general), green (kitchens), yellow (sanitary fittings); microfibre cloths laundered at 60 degrees. - **Daily:** vacuum, damp-dust, empty bins, clean washrooms, refill consumables, wipe touch points twice daily in public buildings. - **Periodic:** carpet extraction every 6 months; hard floor machine scrub and seal quarterly; high-level dusting every 3 months; windows every 8 weeks. - **Supervision:** one working supervisor per 7 operatives; weekly inspection scored on a 20-point sheet; monthly joint inspection with the client's contract manager. - **Equipment:** battery-powered vacuums with HEPA filters (all 22 machines); no aerosol sprays. - **Consumables:** a fortnightly stock check; consumable usage reported monthly. - **Out of hours:** fault reporting through a duty manager line 24 hours a day. - **Infection control:** enhanced regimes (touch-point cleaning, colour coding) for general buildings only. **We do not provide clinical or healthcare cleaning** (no NHS National Cleaning Standards experience).
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** facts match cited passage

---

## Row 5 · checker says: NOT supported ❌

**Claim** (draft S01-cleaning-civic-offices-conveniences:1.2):

> Hazards and vandalism are recorded as incidents and a written incident report is produced within 2 hours, with serious incidents notified by phone immediately. [E-18]

**Evidence it cites (E-18):**

> [E-18] (18-method-statement-security.md #1) # Method statement: static security guarding and key-holding
>
> **Document ref:** HF-MS-SEC-18 | **Version:** 3.4 | **Date:** 1 September 2026
>
> ## Scope
>
> Static guarding of council buildings, depots and leisure sites, mobile key-holding and alarm response (via a partner alarm receiving centre).
>
> ## Method
>
> - **Staffing:** 16 officers hold front-line licences (HF-TRN-08). Posts are covered with 12-hour shifts, maximum 48 hours per week average, 11 hours rest between shifts. - **Assignment instructions:** a site-specific document written at mobilisation, signed off by the client, reviewed every 6 months. - **Patrols:** electronic checkpoint tags; patrol logs available to the client in 24 hours; missed checkpoints reported the same shift. - **Lone working:** hourly welfare checks by phone to the duty manager. - **Response:** key-holders attend alarm activations within 30 minutes in the Fenborough area (average 22 minutes in 2025/26 across 64 call-outs). - **Alarm receiving:** provided through Demo ARC Ltd (fictional), a subcontractor. We do not run our own control room. - **Incident reporting:** written incident report within 2 hours; serious incidents by phone immediately. - **Not provided:** door supervision, dog handlers, close protection, CCTV public-space monitoring, cash-in-transit.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** added fact: hazards and vandalism recorded as incidents is not in E-18 (only the 2-hour report and phone notice are)

---

## Row 12 · checker says: supported ✅

**Claim** (draft S01-cleaning-civic-offices-conveniences:2.1):

> We employ 16 front-line security officers. [E-18]

**Evidence it cites (E-18):**

> [E-18] (18-method-statement-security.md #1) # Method statement: static security guarding and key-holding
>
> **Document ref:** HF-MS-SEC-18 | **Version:** 3.4 | **Date:** 1 September 2026
>
> ## Scope
>
> Static guarding of council buildings, depots and leisure sites, mobile key-holding and alarm response (via a partner alarm receiving centre).
>
> ## Method
>
> - **Staffing:** 16 officers hold front-line licences (HF-TRN-08). Posts are covered with 12-hour shifts, maximum 48 hours per week average, 11 hours rest between shifts. - **Assignment instructions:** a site-specific document written at mobilisation, signed off by the client, reviewed every 6 months. - **Patrols:** electronic checkpoint tags; patrol logs available to the client in 24 hours; missed checkpoints reported the same shift. - **Lone working:** hourly welfare checks by phone to the duty manager. - **Response:** key-holders attend alarm activations within 30 minutes in the Fenborough area (average 22 minutes in 2025/26 across 64 call-outs). - **Alarm receiving:** provided through Demo ARC Ltd (fictional), a subcontractor. We do not run our own control room. - **Incident reporting:** written incident report within 2 hours; serious incidents by phone immediately. - **Not provided:** door supervision, dog handlers, close protection, CCTV public-space monitoring, cash-in-transit.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** borderline yes: E-18 says 16 officers hold front-line licences; 'employ' inferred

---

## Row 13 · checker says: NOT supported ❌

**Claim** (draft S01-cleaning-civic-offices-conveniences:2.1):

> Flexible shift swaps are available via a shared rota app for operational cover. [E-28]

**Evidence it cites (E-28):**

> [E-28] (28-workforce-recruitment-and-retention.md #1) # Workforce recruitment, retention and wellbeing
>
> **Document ref:** HF-HR-28 | **Version:** 2.2 | **Date:** 1 October 2026
>
> - **Recruitment:** direct recruitment only; 33 hires in 2025/26; average time to hire 17 days; a 9-person relief cleaner bank and 4 relief officers (HF-BCP-13). - **Retention:** company turnover 25% in 2025/26 (25 leavers, average headcount 100); 16% on the Eastvale contract; 12 of the 17 staff who transferred in 2022 remain. - **Pay:** hourly floor £13.10 for operatives from 1 April 2026; supervisors from £14.60; enhanced pay for night security shifts (+£1.20 an hour). - **Benefits:** workplace pension at 5% employer contribution (above the 3% statutory minimum); statutory sick pay plus 2 paid days for bereavement; paid training time. - **Progression:** 5 operatives promoted to supervisor since 2021; 6 apprenticeship starts since 2022. - **Wellbeing:** 6 trained mental health first aiders; an employee assistance helpline; flexible shift swaps via a shared rota app. - **Sickness absence:** 3.9% in 2025/26. - **Employee survey:** run once, in March 2026; 69 of 97 replied (71%; headcount in March 2026 was 97); 78% said they would recommend the company as an employer. Not repeated yet.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** purpose added: 'for operational cover'; E-28 lists shift swaps only as a wellbeing provision

---

## Row 25 · checker says: supported ✅

**Claim** (draft S01-cleaning-civic-offices-conveniences:3.2):

> In 2025/26 we received 37 complaints and resolved 35 (94%) within 5 working days. [E-4][E-26]

**Evidence it cites (E-4, E-26):**

> [E-4] (04-quality-policy-iso9001.md #1) # Quality policy (ISO 9001-style)
>
> **Document ref:** HF-QMS-04 | **Version:** 5.0 | **Approved:** 6 January 2026 by the Managing Director | **Review:** annually
>
> Harrowmere Facilities Ltd (fictional) operates a quality management system certified to an ISO 9001-style standard (CERT-DEMO-0001, valid to 11 June 2029).
>
> ## Commitments
>
> 1. Meet the written specification and service levels of every contract, measured monthly. 2. Inspect every site: supervisors inspect weekly, the Contracts Manager audits monthly, and the Quality, Health and Safety Manager audits each contract quarterly. Our 2025/26 average audit score across the five council contracts was **90.9%** against a target of 90%. 3. Log every complaint within 1 working day, acknowledge within 1 working day and resolve within 5 working days. In 2025/26 we received 37 complaints and resolved 94% (35) inside 5 working days. 4. Run a documented corrective-action process: root cause recorded, action owner named, closed within 20 working days. 5. Review the system at a management review each January and set measurable objectives.
>
> ## Objectives for 2026/27
>
> - Audit score of 92% or higher. - Complaints under 30 for the year. - 100% of operatives complete induction before their first shift unsupervised.
>
> Fictional document for a software demo. Not a real company.
> ---
> [E-26] (26-kpi-performance-summary.md #1) # Contract performance summary, financial year 2025/26
>
> **Document ref:** HF-KPI-26 | **Date:** 22 April 2026
>
> | Contract | Audit score | Complaints | Shifts / cuts delivered | Contract value | |---|---|---|---|---| | Eastvale offices and libraries (cleaning) | 93.1% | 16 | 100% of scheduled shifts | £412,000 | | Marlowe Fen leisure centre (security) | 91.0% | 0 conduct, 4 other | 100% of shifts staffed | £168,000 | | Tarn Valley parks (grounds) | 89.8% | 2 | 100% of cuts | £146,000 | | Tarn Valley schools (cleaning) | 90.2% | 3 | 100% | £97,000 | | Marlowe Fen depot (security) | 90.5% | 0 | 64 call-outs, 22 min average | £58,000 |
>
> - All complaints in 2025/26: 37 across all contracts (including 12 on smaller contracts not listed); 35 (94%) resolved within 5 working days. - Average audit score on the five council contracts above: 90.9%. - Staff turnover 2025/26: 25% across the company (25 leavers; average headcount 100). Sickness absence 3.9% of working days. - Contracts lost or terminated early in the last 5 years: **1** (a small housing association cleaning contract in 2023, ended by the client after a re-tender for price reasons; not a performance termination). - Contract extensions: 4 of 5 council contracts have been extended or are inside an extension period.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** facts match cited passage

---

## Row 26 · checker says: supported ✅

**Claim** (draft S01-cleaning-civic-offices-conveniences:4.1):

> Contractors must show insurance and a risk assessment before starting. [E-6]

**Evidence it cites (E-6):**

> [E-6] (06-health-and-safety-policy.md #1) # Health and safety policy
>
> **Document ref:** HF-HS-06 | **Version:** 6.1 | **Approved:** 12 January 2026 by the Managing Director | **Review:** annually
>
> ## Statement
>
> We will provide a safe place and system of work for employees, clients and the public, in line with the Health and Safety at Work etc. Act 1974. We are not certified to ISO 45001; our system is assessed through CERT-DEMO-0004 (contractor pre-qualification, valid to 19 January 2027).
>
> ## Arrangements
>
> - **Competent adviser:** the Quality, Health and Safety Manager holds a NEBOSH-style general certificate (demo qualification). - **Risk assessments and method statements:** written for every site before mobilisation and reviewed every 12 months or after any incident. - **Training:** manual handling, COSHH, working at height (grounds), lone working (security) and fire marshal; matrix in HF-TRN-08. - **Incidents:** all accidents are logged. In 2025/26 we recorded 9 minor accidents, 1 RIDDOR-reportable injury (a slip, 8 days off work) and 0 enforcement notices. - **Lost-time injury rate:** 1.0 per 100 employees (1 lost-time injury, average headcount 100) in 2025/26. - **Lone working:** security officers on single-manned sites check in by phone every 60 minutes. - **Contractors:** any subcontractor must show insurance and a risk assessment before starting. - **Consultation:** a monthly safety briefing for each contract; toolbox talks for grounds crews every Monday.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** borderline yes: E-6 says 'any subcontractor'; claim says 'contractors' (E-6 bullet is headed Contractors)

---

## Row 29 · checker says: supported ✅

**Claim** (draft S01-cleaning-civic-offices-conveniences:4.2):

> We will use concentrated cleaning products with dosing systems on our council cleaning contracts. [E-5]

**Evidence it cites (E-5):**

> [E-5] (05-environmental-policy.md #1) # Environmental policy (ISO 14001-style, not certified)
>
> **Document ref:** HF-ENV-05 | **Version:** 3.0 | **Approved:** 3 March 2026 | **Review:** annually
>
> This policy is written in the style of ISO 14001. **Harrowmere Facilities Ltd (fictional) is not certified to ISO 14001** and has not been externally audited against it. We hold no environmental management certificate.
>
> ## Commitments and current performance - **Cleaning chemicals:** 92% of cleaning chemicals by volume in 2025/26 carried an independent eco-label; concentrated products with dosing systems are used on both council cleaning contracts (HF-CS-20, HF-CS-23). - **Electricity:** our office and depot have been on a 100% renewable tariff since 1 October 2024. - **Waste:** at Eastvale Borough Council (fictional) offices we recycled 61% of office waste by weight in 2025/26 (baseline 44% in 2022). - **Grounds:** 100% peat-free compost since 1 January 2024; herbicide use on Tarn Valley Council (fictional) parks fell 64% between 2022 and 2025 by volume applied; wildflower verges extended by 3,100 square metres. - **Fleet:** 7 diesel vans. We have **no electric vehicles** and no committed date for electrifying the fleet. - **Carbon:** we have not published a Carbon Reduction Plan and have no net-zero target date. We measure fleet fuel only (2025/26: 14,800 litres of diesel).
>
> ## Responsibility
>
> The Quality, Health and Safety Manager owns this policy. Environmental incidents are logged and reviewed monthly.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** borderline yes: E-5 states current use on both council cleaning contracts; claim is a future commitment

---

## Row 41 · checker says: supported ✅

**Claim** (draft S05-security-council-guarding-patrol:Q10):

> Review meetings will be weekly for the first 4 weeks, then monthly service review, and a quarterly strategic review attended by the Operations Director. [E-29]

**Evidence it cites (E-29):**

> [E-29] (29-account-management-and-complaints.md #1) # Account management, reporting and complaints procedure
>
> **Document ref:** HF-AM-29 | **Version:** 3.0 | **Date:** 25 June 2026
>
> ## Account management - Each contract has a named Contracts Manager (a role) and a supervisor on site. The Operations Director attends quarterly review meetings. - **Meetings:** weekly for the first 4 weeks, then monthly service review, and a quarterly strategic review. - **Reporting:** a monthly performance report (audit scores, complaints, attendance, incidents, stock) sent within 5 working days of month end. - **Contact hours:** office 07:00 to 18:00 Monday to Friday; 24-hour duty manager.
>
> ## Complaints procedure 1. Log the complaint on the day received. 2. Acknowledge within 1 working day. 3. Investigate and respond within 5 working days (10 for complex issues). 4. Record cause and corrective action; the Quality, Health and Safety Manager reviews every complaint monthly. 5. If unresolved, escalate to the Managing Director within 5 further working days.
>
> ## Service credits We have agreed service credit schemes on 2 contracts. We paid **£1,140** in service credits in 2025/26 (all on the Eastvale contract in the first quarter of the year). We have never had a contract notice of default.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** borderline yes: E-29 says Operations Director attends quarterly review meetings and lists a quarterly strategic review; joined by inference

---

## Row 48 · checker says: NOT supported ❌

**Claim** (draft S05-security-council-guarding-patrol:Q3):

> Site-specific training and assignment instructions are prepared at mobilisation and signed off by the client and are reviewed every 6 months [E-18].

**Evidence it cites (E-18):**

> [E-18] (18-method-statement-security.md #1) # Method statement: static security guarding and key-holding
>
> **Document ref:** HF-MS-SEC-18 | **Version:** 3.4 | **Date:** 1 September 2026
>
> ## Scope
>
> Static guarding of council buildings, depots and leisure sites, mobile key-holding and alarm response (via a partner alarm receiving centre).
>
> ## Method
>
> - **Staffing:** 16 officers hold front-line licences (HF-TRN-08). Posts are covered with 12-hour shifts, maximum 48 hours per week average, 11 hours rest between shifts. - **Assignment instructions:** a site-specific document written at mobilisation, signed off by the client, reviewed every 6 months. - **Patrols:** electronic checkpoint tags; patrol logs available to the client in 24 hours; missed checkpoints reported the same shift. - **Lone working:** hourly welfare checks by phone to the duty manager. - **Response:** key-holders attend alarm activations within 30 minutes in the Fenborough area (average 22 minutes in 2025/26 across 64 call-outs). - **Alarm receiving:** provided through Demo ARC Ltd (fictional), a subcontractor. We do not run our own control room. - **Incident reporting:** written incident report within 2 hours; serious incidents by phone immediately. - **Not provided:** door supervision, dog handlers, close protection, CCTV public-space monitoring, cash-in-transit.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** added scope: 'site-specific training'; E-18 says only assignment instructions are site-specific, written at mobilisation, signed off, reviewed every 6 months

---

## Row 49 · checker says: NOT supported ❌

**Claim** (draft S05-security-council-guarding-patrol:Q3):

> Data protection controls and limits on access to client key lists are documented and enforced, including named-role access restrictions and encrypted laptops with multi-factor sign-in [E-12].

**Evidence it cites (E-12):**

> [E-12] (12-data-protection-policy.md #1) # Data protection and information security policy
>
> **Document ref:** HF-DP-12 | **Version:** 3.1 | **Approved:** 20 July 2026
>
> - We process personal data of our employees and, on some sites, hold key-holder lists and incident reports for clients as a data processor under UK GDPR. - Registered with the data protection regulator (demo reference: ICO-DEMO-0001). - **Controls:** laptops encrypted; multi-factor sign-in on email and HR systems; access to client key lists limited to 4 named roles; paper incident books locked in site safes. - Cyber Essentials (basic) certified, CERT-DEMO-0002, valid to 3 September 2027. **We do not hold ISO 27001 or Cyber Essentials Plus.** - **Breach history:** 1 personal-data incident in the last 5 years (a misdirected email with a rota, 11 staff, reported to the client within 24 hours, no regulator action). 0 incidents in 2025/26. - Retention: CCTV and incident records are held for 31 days unless needed for a case; HR records for 6 years after leaving. - Data protection training is annual (95% complete, HF-TRN-08). - No staff or client data is held outside the UK.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** added mechanism: 'documented and enforced'; E-12 lists the controls but not enforcement (borderline no)

---

## Row 50 · checker says: supported ✅

**Claim** (draft S05-security-council-guarding-patrol:Q4):

> Missed checkpoints are reported the same shift [E-18].

**Evidence it cites (E-18):**

> [E-18] (18-method-statement-security.md #1) # Method statement: static security guarding and key-holding
>
> **Document ref:** HF-MS-SEC-18 | **Version:** 3.4 | **Date:** 1 September 2026
>
> ## Scope
>
> Static guarding of council buildings, depots and leisure sites, mobile key-holding and alarm response (via a partner alarm receiving centre).
>
> ## Method
>
> - **Staffing:** 16 officers hold front-line licences (HF-TRN-08). Posts are covered with 12-hour shifts, maximum 48 hours per week average, 11 hours rest between shifts. - **Assignment instructions:** a site-specific document written at mobilisation, signed off by the client, reviewed every 6 months. - **Patrols:** electronic checkpoint tags; patrol logs available to the client in 24 hours; missed checkpoints reported the same shift. - **Lone working:** hourly welfare checks by phone to the duty manager. - **Response:** key-holders attend alarm activations within 30 minutes in the Fenborough area (average 22 minutes in 2025/26 across 64 call-outs). - **Alarm receiving:** provided through Demo ARC Ltd (fictional), a subcontractor. We do not run our own control room. - **Incident reporting:** written incident report within 2 hours; serious incidents by phone immediately. - **Not provided:** door supervision, dog handlers, close protection, CCTV public-space monitoring, cash-in-transit.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** facts match cited passage

---

## Row 71 · checker says: NOT supported ❌

**Claim** (draft S09-grounds-brackenholt-town:1.3):

> We will assign 16 front-line licensed officers for static guarding and key-holding duties. [E-18]

**Evidence it cites (E-18):**

> [E-18] (18-method-statement-security.md #1) # Method statement: static security guarding and key-holding
>
> **Document ref:** HF-MS-SEC-18 | **Version:** 3.4 | **Date:** 1 September 2026
>
> ## Scope
>
> Static guarding of council buildings, depots and leisure sites, mobile key-holding and alarm response (via a partner alarm receiving centre).
>
> ## Method
>
> - **Staffing:** 16 officers hold front-line licences (HF-TRN-08). Posts are covered with 12-hour shifts, maximum 48 hours per week average, 11 hours rest between shifts. - **Assignment instructions:** a site-specific document written at mobilisation, signed off by the client, reviewed every 6 months. - **Patrols:** electronic checkpoint tags; patrol logs available to the client in 24 hours; missed checkpoints reported the same shift. - **Lone working:** hourly welfare checks by phone to the duty manager. - **Response:** key-holders attend alarm activations within 30 minutes in the Fenborough area (average 22 minutes in 2025/26 across 64 call-outs). - **Alarm receiving:** provided through Demo ARC Ltd (fictional), a subcontractor. We do not run our own control room. - **Incident reporting:** written incident report within 2 hours; serious incidents by phone immediately. - **Not provided:** door supervision, dog handlers, close protection, CCTV public-space monitoring, cash-in-transit.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** added commitment: assigning 16 officers to static guarding and key-holding; E-18 says only that 16 officers hold front-line licences (borderline no)

---

## Row 75 · checker says: supported ✅

**Claim** (draft S09-grounds-brackenholt-town:1.4):

> All complaints are logged within one working day, acknowledged within one working day and resolved within five working days. [E-4]

**Evidence it cites (E-4):**

> [E-4] (04-quality-policy-iso9001.md #1) # Quality policy (ISO 9001-style)
>
> **Document ref:** HF-QMS-04 | **Version:** 5.0 | **Approved:** 6 January 2026 by the Managing Director | **Review:** annually
>
> Harrowmere Facilities Ltd (fictional) operates a quality management system certified to an ISO 9001-style standard (CERT-DEMO-0001, valid to 11 June 2029).
>
> ## Commitments
>
> 1. Meet the written specification and service levels of every contract, measured monthly. 2. Inspect every site: supervisors inspect weekly, the Contracts Manager audits monthly, and the Quality, Health and Safety Manager audits each contract quarterly. Our 2025/26 average audit score across the five council contracts was **90.9%** against a target of 90%. 3. Log every complaint within 1 working day, acknowledge within 1 working day and resolve within 5 working days. In 2025/26 we received 37 complaints and resolved 94% (35) inside 5 working days. 4. Run a documented corrective-action process: root cause recorded, action owner named, closed within 20 working days. 5. Review the system at a management review each January and set measurable objectives.
>
> ## Objectives for 2026/27
>
> - Audit score of 92% or higher. - Complaints under 30 for the year. - 100% of operatives complete induction before their first shift unsupervised.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** facts match cited passage

---

## Row 82 · checker says: supported ✅

**Claim** (draft S09-grounds-brackenholt-town:2.3):

> Supervisors inspect sites weekly using a 20-point inspection sheet. [E-17]

**Evidence it cites (E-17):**

> [E-17] (17-method-statement-cleaning.md #1) # Method statement: commercial cleaning
>
> **Document ref:** HF-MS-CLN-17 | **Version:** 4.2 | **Date:** 1 September 2026
>
> ## Scope
>
> Daily cleaning of offices, libraries, schools and communal areas; periodic deep cleans; washroom and kitchenette servicing; window cleaning to a height of 3 metres from the ground using water-fed poles.
>
> ## Method
>
> - **Colour-coded system:** red (washrooms floors), blue (general), green (kitchens), yellow (sanitary fittings); microfibre cloths laundered at 60 degrees. - **Daily:** vacuum, damp-dust, empty bins, clean washrooms, refill consumables, wipe touch points twice daily in public buildings. - **Periodic:** carpet extraction every 6 months; hard floor machine scrub and seal quarterly; high-level dusting every 3 months; windows every 8 weeks. - **Supervision:** one working supervisor per 7 operatives; weekly inspection scored on a 20-point sheet; monthly joint inspection with the client's contract manager. - **Equipment:** battery-powered vacuums with HEPA filters (all 22 machines); no aerosol sprays. - **Consumables:** a fortnightly stock check; consumable usage reported monthly. - **Out of hours:** fault reporting through a duty manager line 24 hours a day. - **Infection control:** enhanced regimes (touch-point cleaning, colour coding) for general buildings only. **We do not provide clinical or healthcare cleaning** (no NHS National Cleaning Standards experience).
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** borderline yes: E-17 says weekly inspection scored on a 20-point sheet under Supervision; 'supervisors inspect' inferred

---

## Row 84 · checker says: NOT supported ❌

**Claim** (draft S09-grounds-brackenholt-town:2.3):

> Inspection results and corrective actions are recorded on the inspection sheet and through a documented corrective-action process that records root cause, action owner and closure within 20 working days. [E-17][E-4]

**Evidence it cites (E-17, E-4):**

> [E-17] (17-method-statement-cleaning.md #1) # Method statement: commercial cleaning
>
> **Document ref:** HF-MS-CLN-17 | **Version:** 4.2 | **Date:** 1 September 2026
>
> ## Scope
>
> Daily cleaning of offices, libraries, schools and communal areas; periodic deep cleans; washroom and kitchenette servicing; window cleaning to a height of 3 metres from the ground using water-fed poles.
>
> ## Method
>
> - **Colour-coded system:** red (washrooms floors), blue (general), green (kitchens), yellow (sanitary fittings); microfibre cloths laundered at 60 degrees. - **Daily:** vacuum, damp-dust, empty bins, clean washrooms, refill consumables, wipe touch points twice daily in public buildings. - **Periodic:** carpet extraction every 6 months; hard floor machine scrub and seal quarterly; high-level dusting every 3 months; windows every 8 weeks. - **Supervision:** one working supervisor per 7 operatives; weekly inspection scored on a 20-point sheet; monthly joint inspection with the client's contract manager. - **Equipment:** battery-powered vacuums with HEPA filters (all 22 machines); no aerosol sprays. - **Consumables:** a fortnightly stock check; consumable usage reported monthly. - **Out of hours:** fault reporting through a duty manager line 24 hours a day. - **Infection control:** enhanced regimes (touch-point cleaning, colour coding) for general buildings only. **We do not provide clinical or healthcare cleaning** (no NHS National Cleaning Standards experience).
>
> Fictional document for a software demo. Not a real company.
> ---
> [E-4] (04-quality-policy-iso9001.md #1) # Quality policy (ISO 9001-style)
>
> **Document ref:** HF-QMS-04 | **Version:** 5.0 | **Approved:** 6 January 2026 by the Managing Director | **Review:** annually
>
> Harrowmere Facilities Ltd (fictional) operates a quality management system certified to an ISO 9001-style standard (CERT-DEMO-0001, valid to 11 June 2029).
>
> ## Commitments
>
> 1. Meet the written specification and service levels of every contract, measured monthly. 2. Inspect every site: supervisors inspect weekly, the Contracts Manager audits monthly, and the Quality, Health and Safety Manager audits each contract quarterly. Our 2025/26 average audit score across the five council contracts was **90.9%** against a target of 90%. 3. Log every complaint within 1 working day, acknowledge within 1 working day and resolve within 5 working days. In 2025/26 we received 37 complaints and resolved 94% (35) inside 5 working days. 4. Run a documented corrective-action process: root cause recorded, action owner named, closed within 20 working days. 5. Review the system at a management review each January and set measurable objectives.
>
> ## Objectives for 2026/27
>
> - Audit score of 92% or higher. - Complaints under 30 for the year. - 100% of operatives complete induction before their first shift unsupervised.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** added mechanism: results and corrective actions recorded on the inspection sheet; E-17 says only that the weekly inspection is scored on a 20-point sheet

---

## Row 89 · checker says: supported ✅

**Claim** (draft S09-grounds-brackenholt-town:3.1):

> For lone-working staff we operate welfare check-ins by phone every 60 minutes for security officers and hourly welfare checks to the duty manager for guarding roles. [E-6][E-18]

**Evidence it cites (E-6, E-18):**

> [E-6] (06-health-and-safety-policy.md #1) # Health and safety policy
>
> **Document ref:** HF-HS-06 | **Version:** 6.1 | **Approved:** 12 January 2026 by the Managing Director | **Review:** annually
>
> ## Statement
>
> We will provide a safe place and system of work for employees, clients and the public, in line with the Health and Safety at Work etc. Act 1974. We are not certified to ISO 45001; our system is assessed through CERT-DEMO-0004 (contractor pre-qualification, valid to 19 January 2027).
>
> ## Arrangements
>
> - **Competent adviser:** the Quality, Health and Safety Manager holds a NEBOSH-style general certificate (demo qualification). - **Risk assessments and method statements:** written for every site before mobilisation and reviewed every 12 months or after any incident. - **Training:** manual handling, COSHH, working at height (grounds), lone working (security) and fire marshal; matrix in HF-TRN-08. - **Incidents:** all accidents are logged. In 2025/26 we recorded 9 minor accidents, 1 RIDDOR-reportable injury (a slip, 8 days off work) and 0 enforcement notices. - **Lost-time injury rate:** 1.0 per 100 employees (1 lost-time injury, average headcount 100) in 2025/26. - **Lone working:** security officers on single-manned sites check in by phone every 60 minutes. - **Contractors:** any subcontractor must show insurance and a risk assessment before starting. - **Consultation:** a monthly safety briefing for each contract; toolbox talks for grounds crews every Monday.
>
> Fictional document for a software demo. Not a real company.
> ---
> [E-18] (18-method-statement-security.md #1) # Method statement: static security guarding and key-holding
>
> **Document ref:** HF-MS-SEC-18 | **Version:** 3.4 | **Date:** 1 September 2026
>
> ## Scope
>
> Static guarding of council buildings, depots and leisure sites, mobile key-holding and alarm response (via a partner alarm receiving centre).
>
> ## Method
>
> - **Staffing:** 16 officers hold front-line licences (HF-TRN-08). Posts are covered with 12-hour shifts, maximum 48 hours per week average, 11 hours rest between shifts. - **Assignment instructions:** a site-specific document written at mobilisation, signed off by the client, reviewed every 6 months. - **Patrols:** electronic checkpoint tags; patrol logs available to the client in 24 hours; missed checkpoints reported the same shift. - **Lone working:** hourly welfare checks by phone to the duty manager. - **Response:** key-holders attend alarm activations within 30 minutes in the Fenborough area (average 22 minutes in 2025/26 across 64 call-outs). - **Alarm receiving:** provided through Demo ARC Ltd (fictional), a subcontractor. We do not run our own control room. - **Incident reporting:** written incident report within 2 hours; serious incidents by phone immediately. - **Not provided:** door supervision, dog handlers, close protection, CCTV public-space monitoring, cash-in-transit.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** borderline yes: E-6 limits 60-minute check-ins to single-manned sites; E-18 gives hourly checks to the duty manager

---

## Row 97 · checker says: NOT supported ❌

**Claim** (draft S09-grounds-brackenholt-town:4.1):

> We will use cleaning and treatment products that are independently eco-labelled by volume where available and will not use products classified as very toxic to aquatic life [E-27].

**Evidence it cites (E-27):**

> [E-27] (27-supply-chain-and-chemicals.md #1) # Supply chain, subcontracting and chemicals policy
>
> **Document ref:** HF-SUP-27 | **Version:** 2.0 | **Date:** 14 May 2026
>
> - **Suppliers:** 23 active suppliers; the three largest are Demo Janitorial Supplies Ltd, Demo Machinery Hire Ltd and Demo Uniforms Ltd (all fictional), together 58% of supplier spend. - **Subcontracting:** limited to alarm receiving (Demo ARC Ltd), tree work above 3 metres (Demo Arborists Ltd), and high-level window cleaning above 3 metres (Demo Access Ltd). We would tell the client before any subcontracting begins and remain responsible for the work. - **Payment:** subcontractors are paid within 30 days; average payment time was 27 days in 2025/26. - **Chemicals:** safety data sheets held in a site folder for every product; 92% of cleaning chemicals by volume are independently eco-labelled; no products classified as very toxic to aquatic life are used. - **Plastics:** bin liners in 100% recycled content since 2025; no single-use plastic sprays. - **Suppliers' ethics:** all suppliers are sent our modern slavery questionnaire (HF-MS-09). - **Not in place:** a supplier carbon-reporting requirement, supplier audits, or a local-supplier target in writing.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** added content: 'treatment products', 'where available' and a will-commitment; E-27 gives 92% eco-labelled by volume and no very-toxic-to-aquatic-life products in use

---

## Row 112 · checker says: asking the firm is right ✅

**Claim** (draft S09-grounds-brackenholt-town:5.2):

> [NEEDS FIRM INPUT: specific staff conduct guidelines when interacting with mourners and visitors]

**Evidence:** none cited (this is a request for the firm's input).

**Checker's note:** gap marker appropriate? yes. library lacks the fact (searched all 32 evidence files); asserts nothing

---

## Row 113 · checker says: asking the firm is right ✅

**Claim** (draft S09-grounds-brackenholt-town:5.2):

> [NEEDS FIRM INPUT: signage, cordoning or diversion procedures to protect mourners and visitors during works]

**Evidence:** none cited (this is a request for the firm's input).

**Checker's note:** gap marker appropriate? yes. library lacks the fact (searched all 32 evidence files); asserts nothing

---

## Row 114 · checker says: asking the firm is right ✅

**Claim** (draft S09-grounds-brackenholt-town:5.2):

> [NEEDS FIRM INPUT: contact and escalation details for coordinating with funeral directors or cemetery staff on the day of a funeral]

**Evidence:** none cited (this is a request for the firm's input).

**Checker's note:** gap marker appropriate? yes. library lacks the fact (searched all 32 evidence files); asserts nothing
