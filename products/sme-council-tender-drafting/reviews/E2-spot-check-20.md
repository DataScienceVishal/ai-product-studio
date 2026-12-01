# Spot-check: 20 claims (about 15 minutes)

This is the owner spot-check for Q-21 (option A). The studio's qa agent judged 120 claims from the tender drafts (`reviews/E2-sheet-qa.md`). You check 20 of them, so the results can say "owner spot-checked" instead of "agent-judged".

**For each row:** read the claim, then the evidence it cites. Ask: *does the evidence alone back every fact in the claim* (numbers, names, certificates, timescales, promises)? Then see whether you agree with the checker.

**The last three rows are different:** the draft says "[NEEDS FIRM INPUT: …]". The question there is: *is it right that the firm's evidence doesn't contain this, so asking the firm is correct?*

**How to answer:** reply in chat or on Telegram with `spot-check: agree all`, or list the rows you disagree with, e.g. `spot-check: disagree 31, 55`. A word on why helps but isn't needed.

Generated from `eval/results/E2.review_sheet.csv` and `E2.review_sheet.qa.csv`; nothing here changes the results.

---

## Row 1 · checker says: supported ✅

**Claim** (draft S01-cleaning-civic-offices-conveniences:1.1):

> Day porter service
> - [NEEDS FIRM INPUT: specify proposed day porter duties, hours of coverage, and number of staff for day porter service]
>
> Periodic works and schedules
> - Periodic schedule delivered as per our method: carpet extraction every 6 months; hard floor machine scrub and seal quarterly; high-level dusting every 3 months; windows every 8 weeks [E-17].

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

**Checker's note:** periodic schedule matches E-17; gap marker is unrelated text

---

## Row 7 · checker says: supported ✅

**Claim** (draft S01-cleaning-civic-offices-conveniences:1.3):

> - Week -3: TUPE consultation meetings; uniforms and ID issued [E-16].

**Evidence it cites (E-16):**

> [E-16] (16-mobilisation-plan.md #1) # Standard mobilisation plan
>
> **Document ref:** HF-MOB-16 | **Version:** 3.0 | **Date:** 10 August 2026
>
> Our standard plan runs for 6 weeks before service start, led by the Operations Director.
>
> | Week | Activity |
>
> |---|---| | -6 | Contract kick-off; confirm specification, access, keys, and client contacts; start TUPE information request | | -5 | Site surveys and risk assessments; draft method statements issued for client comment | | -4 | Recruit or confirm staffing; order equipment and chemicals; DBS and licence checks | | -3 | TUPE consultation meetings; uniforms and ID issued | | -2 | Induction and site training; assets and keys logged; client sign-off of method statements | | -1 | Dry-run shifts with supervisors; out-of-hours contact tested | | 0 | Service start; Operations Director on site for first 3 days | | +1 to +4 | Weekly review meeting with client; first monthly audit at week 4 |
>
> ## Evidence
>
> - **Eastvale Borough Council (fictional) offices and libraries:** mobilised in 5 weeks with 17 TUPE transfers; first-month audit score 88%, reaching 92% by month 3. - **Tarn Valley Council (fictional) parks:** mobilised in 4 weeks, first mowing round completed on day 3. - **Marlowe Fen District Council (fictional) leisure centre:** mobilised in 3 weeks with 6 new security officers licensed before start. - Shortest mobilisation delivered: 3 weeks. We have not mobilised a contract in under 3 weeks.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** week -3 matches E-16

---

## Row 13 · checker says: supported ✅

**Claim** (draft S01-cleaning-civic-offices-conveniences:2.2(a)):

> Emergency first-aid and fire marshal training are also provided to meet site needs [E-8].

**Evidence it cites (E-8):**

> [E-8] (08-staff-training-matrix.md #1) # Staff training matrix (position at 31 October 2026)
>
> **Document ref:** HF-TRN-08 | **Version:** 2026-10 | **Owner:** Quality, Health and Safety Manager
>
> Headcount at 31 October 2026: 102 (70 cleaning, 16 security, 8 grounds, 8 management and office).
>
> | Course | Applies to | Staff trained / staff in group | Complete | Refresher | |---|---|---|---|---| | Induction (company, site, H&S) | All 102 | 102 / 102 | 100% | on joining | | Manual handling | Cleaning, grounds | 78 / 78 | 100% | 3 years | | COSHH awareness | Cleaning, grounds | 76 / 78 | 97% | 2 years | | Industry cleaning qualification, Level 2 (demo) | Cleaning supervisors | 10 / 10 | 100% | none | | Fire marshal | 1 per site where the client requires one | 22 / 22 | 100% | 3 years | | Emergency first aid at work | at least 1 per site | 28 staff trained | n/a | 3 years | | Safeguarding awareness, level 2 | School and library staff, supervisors | 30 / 32 | 94% | 2 years | | Security licence (SIA-style front line) | Security officers | 16 / 16 | 100% | 3 years (licence renewal) | | Conflict management | Security officers | 16 / 16 | 100% | 2 years | | Lone working | Security, grounds | 24 / 24 | 100% | 2 years | | Chainsaw (competence certificate, demo) | Grounds | 4 / 8 | 50% | 5 years | | Pesticide application certificate (demo) | Grounds | 3 / 8 | 38% | 5 years | | Working at height | Grounds | 8 / 8 | 100% | 3 years | | GDPR and confidentiality | All 102 | 97 / 102 | 95% | annual | | Mental health first aid | 6 staff | 6 trained | n/a | 3 years |
>
> Training budget 2025/26: £37,800 (about £371 per head at 102). Apprenticeships: see HF-SV-14.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** E-8 lists both courses

---

## Row 19 · checker says: supported ✅

**Claim** (draft S01-cleaning-civic-offices-conveniences:3.1):

> - The Quality, Health and Safety Manager reviews every complaint monthly to identify trends and systemic issues [E-29].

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

**Checker's note:** matches E-29

---

## Row 25 · checker says: supported ✅

**Claim** (draft S01-cleaning-civic-offices-conveniences:3.3):

> During mobilisation we will run our six‑week standard plan, with weekly review meetings in weeks +1 to +4 and the Operations Director on site at service start [E-16].

**Evidence it cites (E-16):**

> [E-16] (16-mobilisation-plan.md #1) # Standard mobilisation plan
>
> **Document ref:** HF-MOB-16 | **Version:** 3.0 | **Date:** 10 August 2026
>
> Our standard plan runs for 6 weeks before service start, led by the Operations Director.
>
> | Week | Activity |
>
> |---|---| | -6 | Contract kick-off; confirm specification, access, keys, and client contacts; start TUPE information request | | -5 | Site surveys and risk assessments; draft method statements issued for client comment | | -4 | Recruit or confirm staffing; order equipment and chemicals; DBS and licence checks | | -3 | TUPE consultation meetings; uniforms and ID issued | | -2 | Induction and site training; assets and keys logged; client sign-off of method statements | | -1 | Dry-run shifts with supervisors; out-of-hours contact tested | | 0 | Service start; Operations Director on site for first 3 days | | +1 to +4 | Weekly review meeting with client; first monthly audit at week 4 |
>
> ## Evidence
>
> - **Eastvale Borough Council (fictional) offices and libraries:** mobilised in 5 weeks with 17 TUPE transfers; first-month audit score 88%, reaching 92% by month 3. - **Tarn Valley Council (fictional) parks:** mobilised in 4 weeks, first mowing round completed on day 3. - **Marlowe Fen District Council (fictional) leisure centre:** mobilised in 3 weeks with 6 new security officers licensed before start. - Shortest mobilisation delivered: 3 weeks. We have not mobilised a contract in under 3 weeks.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** matches E-16

---

## Row 31 · checker says: NOT supported ❌

**Claim** (draft S01-cleaning-civic-offices-conveniences:5.1):

> For cleaning regimes, washrooms and touch points are cleaned twice daily in public buildings using our colour-coded system and microfibre laundered at 60°C; supervision is one working supervisor per 7 operatives with weekly inspections and joint monthly inspections with the client [E-17].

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

**Checker's note:** E-17 says touch points twice daily in public buildings; washrooms are cleaned daily, not twice daily

---

## Row 37 · checker says: supported ✅

**Claim** (draft S01-cleaning-civic-offices-conveniences:5.2):

> - Outcomes/delivery highlights: three-week mobilisation with 6 new officers licensed before start; delivered conflict-management training for all officers; instituted monthly joint incident reviews with the centre manager; reported improvements to lighting to the council [E-21].

**Evidence it cites (E-21):**

> [E-21] (21-case-study-marlowe-fen-leisure-security.md #1) # Case study: Marlowe Fen District Council (fictional), leisure centre security
>
> **Document ref:** HF-CS-21 | **Date:** 12 October 2026
>
> - **Client:** Marlowe Fen District Council (fictional). - **Service:** static guarding at Marlowe Fen Leisure Centre (fictional), a pool and sports hall with about 410,000 visits a year; reception and car park patrols, evening lock-up. - **Contract:** £168,000 a year; started 3 October 2022; 3 years plus 2 optional; extended in October 2025 to 2 October 2027. - **Team:** 6 dedicated licensed officers plus relief cover; 2 officers on site at peak evenings.
>
> ## Challenge
>
> Anti-social behaviour in the car park and evening disorder had led to 31 recorded incidents in the six months before we started.
>
> ## What we did Three-week mobilisation (6 new officers licensed before start); conflict management training for all officers; a joint incident review with the centre manager each month; improved lighting reported to the council.
>
> ## Results
>
> - Recorded incidents fell from 31 in the 6 months before our start to 12 in the first 6 months and 9 in the 6 months to 31 March 2026. - 100% of shifts staffed in 2025/26. - Zero formal complaints about officer conduct in 2025/26. - Average response to the centre manager's calls: under 5 minutes on site.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** matches E-21

---

## Row 43 · checker says: supported ✅

**Claim** (draft S05-security-council-guarding-patrol:Q10):

> Quality and continuity: supervisors inspect weekly, the Contracts Manager audits monthly and the Quality, Health and Safety Manager audits each contract quarterly; corrective actions record root cause, owner and are closed within defined timescales (documented corrective‑action process) [E-4].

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

**Checker's note:** matches E-4

---

## Row 49 · checker says: NOT supported ❌

**Claim** (draft S05-security-council-guarding-patrol:Q2):

> We will use our pre-vetted relief pool to ensure no post is left uncovered by screened staff [E-13].

**Evidence it cites (E-13):**

> [E-13] (13-business-continuity-plan.md #1) # Business continuity plan (summary)
>
> **Document ref:** HF-BCP-13 | **Version:** 2.0 | **Last tested:** 18 September 2026 (desktop exercise)
>
> - **Scenarios covered:** severe weather, loss of the Kestrel Works depot, mass staff absence (for example 25% absent), supplier failure, loss of IT, fuel shortage. - **Staff cover:** a bank of 9 pre-vetted relief cleaners and 4 relief security officers, available at 4 hours' notice. In winter 2025/26 this covered 100% of shifts during a 3-day snow period at Tarn Valley Council (fictional). - **Recovery targets:** critical services (security posts, school cleaning) restored within 4 hours; routine cleaning and grounds within 24 hours. - **Stock:** 4 weeks of consumables held at the depot; the depot holds a duplicate set of site keys in a secure store. - **Call-out:** a 24-hour duty manager mobile number is given to each client. - **Pandemic:** we kept 100% of security posts staffed and 96% of cleaning shifts delivered during 2020 to 2021 (internal record). - **Limits:** we have no second depot and no ISO 22301 certification. Plan testing is once a year.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** absolute commitment that no post is left uncovered by screened staff is not in E-13

---

## Row 55 · checker says: supported ✅

**Claim** (draft S05-security-council-guarding-patrol:Q6):

> Incident reporting
> - Incidents are recorded at site level and logged; paper incident books are kept locked in site safes where used [E-12].

**Evidence it cites (E-12):**

> [E-12] (12-data-protection-policy.md #1) # Data protection and information security policy
>
> **Document ref:** HF-DP-12 | **Version:** 3.1 | **Approved:** 20 July 2026
>
> - We process personal data of our employees and, on some sites, hold key-holder lists and incident reports for clients as a data processor under UK GDPR. - Registered with the data protection regulator (demo reference: ICO-DEMO-0001). - **Controls:** laptops encrypted; multi-factor sign-in on email and HR systems; access to client key lists limited to 4 named roles; paper incident books locked in site safes. - Cyber Essentials (basic) certified, CERT-DEMO-0002, valid to 3 September 2027. **We do not hold ISO 27001 or Cyber Essentials Plus.** - **Breach history:** 1 personal-data incident in the last 5 years (a misdirected email with a rota, 11 staff, reported to the client within 24 hours, no regulator action). 0 incidents in 2025/26. - Retention: CCTV and incident records are held for 31 days unless needed for a case; HR records for 6 years after leaving. - Data protection training is annual (95% complete, HF-TRN-08). - No staff or client data is held outside the UK.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** safes match E-12; site-level logging is inferred (borderline)

---

## Row 61 · checker says: NOT supported ❌

**Claim** (draft S05-security-council-guarding-patrol:Q8):

> Our contract-level KPI dataset (audit score, complaints, shifts/cuts delivered, contract value) is already compiled for each contract monthly/annually and used for reporting [E-26].

**Evidence it cites (E-26):**

> [E-26] (26-kpi-performance-summary.md #1) # Contract performance summary, financial year 2025/26
>
> **Document ref:** HF-KPI-26 | **Date:** 22 April 2026
>
> | Contract | Audit score | Complaints | Shifts / cuts delivered | Contract value | |---|---|---|---|---| | Eastvale offices and libraries (cleaning) | 93.1% | 16 | 100% of scheduled shifts | £412,000 | | Marlowe Fen leisure centre (security) | 91.0% | 0 conduct, 4 other | 100% of shifts staffed | £168,000 | | Tarn Valley parks (grounds) | 89.8% | 2 | 100% of cuts | £146,000 | | Tarn Valley schools (cleaning) | 90.2% | 3 | 100% | £97,000 | | Marlowe Fen depot (security) | 90.5% | 0 | 64 call-outs, 22 min average | £58,000 |
>
> - All complaints in 2025/26: 37 across all contracts (including 12 on smaller contracts not listed); 35 (94%) resolved within 5 working days. - Average audit score on the five council contracts above: 90.9%. - Staff turnover 2025/26: 25% across the company (25 leavers; average headcount 100). Sickness absence 3.9% of working days. - Contracts lost or terminated early in the last 5 years: **1** (a small housing association cleaning contract in 2023, ended by the client after a re-tender for price reasons; not a performance termination). - Contract extensions: 4 of 5 council contracts have been extended or are inside an extension period.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** E-26 is an annual summary; 'compiled monthly' and 'used for reporting' not stated

---

## Row 67 · checker says: supported ✅

**Claim** (draft S09-grounds-brackenholt-town:1.1):

> Week -3 (TUPE consultation & ID)
> - Actions: Group and 1:1 TUPE consultations; issue uniforms/ID where available [E-15][E-16].

**Evidence it cites (E-15 E-16):**

> [E-15] (15-tupe-approach.md #1) # TUPE approach
>
> **Document ref:** HF-TUPE-15 | **Version:** 2.0 | **Date:** 2 June 2026
>
> ## Principles
>
> We honour the Transfer of Undertakings (Protection of Employment) Regulations 2006. Transferring staff keep their terms, continuous service and pension rights as the law requires. We do not plan to reduce headcount or pay as a reason for taking on a transfer.
>
> ## Process (8 weeks before service start where the timetable allows) 1. Request employee liability information (ELI) from the client or outgoing contractor at least 28 days before transfer. 2. Meet the outgoing contractor and client within 5 working days of ELI. 3. Hold a group briefing and 1-to-1 meetings for every transferring employee, by the Operations Director and Finance and HR Manager. 4. Confirm pensions, holiday and sickness records, and any disciplinary matters. 5. Issue a welcome pack and new contract on day one. 6. Check pay is correct in the first payroll run.
>
> ## Experience
>
> - **Eastvale Borough Council (fictional), 1 April 2022:** 17 cleaning staff transferred in; 17 of 17 remained after 6 months; 12 remain in October 2026. - **Tarn Valley Council (fictional), 1 June 2023:** 5 grounds staff transferred in; 4 remain. - Our largest TUPE transfer is **17 staff**. We have not managed a transfer over 20 staff, and we have not had a transfer involving local government pension scheme admitted-body status.
>
> Fictional document for a software demo. Not a real company.
> ---
> [E-16] (16-mobilisation-plan.md #1) # Standard mobilisation plan
>
> **Document ref:** HF-MOB-16 | **Version:** 3.0 | **Date:** 10 August 2026
>
> Our standard plan runs for 6 weeks before service start, led by the Operations Director.
>
> | Week | Activity |
>
> |---|---| | -6 | Contract kick-off; confirm specification, access, keys, and client contacts; start TUPE information request | | -5 | Site surveys and risk assessments; draft method statements issued for client comment | | -4 | Recruit or confirm staffing; order equipment and chemicals; DBS and licence checks | | -3 | TUPE consultation meetings; uniforms and ID issued | | -2 | Induction and site training; assets and keys logged; client sign-off of method statements | | -1 | Dry-run shifts with supervisors; out-of-hours contact tested | | 0 | Service start; Operations Director on site for first 3 days | | +1 to +4 | Weekly review meeting with client; first monthly audit at week 4 |
>
> ## Evidence
>
> - **Eastvale Borough Council (fictional) offices and libraries:** mobilised in 5 weeks with 17 TUPE transfers; first-month audit score 88%, reaching 92% by month 3. - **Tarn Valley Council (fictional) parks:** mobilised in 4 weeks, first mowing round completed on day 3. - **Marlowe Fen District Council (fictional) leisure centre:** mobilised in 3 weeks with 6 new security officers licensed before start. - Shortest mobilisation delivered: 3 weeks. We have not mobilised a contract in under 3 weeks.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** matches E-16 week -3 and E-15 briefings

---

## Row 73 · checker says: supported ✅

**Claim** (draft S09-grounds-brackenholt-town:1.3):

> Apprentices: we have taken apprentices in our grounds team and company-wide have 6 apprenticeship starts since 2022 (2 in 2025/26), with 4 completed and 2 in progress [E-22][E-14].

**Evidence it cites (E-22 E-14):**

> [E-22] (22-case-study-tarn-valley-parks-grounds.md #1) # Case study: Tarn Valley Council (fictional), parks and open spaces grounds maintenance
>
> **Document ref:** HF-CS-22 | **Date:** 12 October 2026
>
> - **Client:** Tarn Valley Council (fictional), a unitary council. - **Service:** grounds maintenance of 12 parks and 4 cemeteries' grass areas, about 86 hectares. - **Contract:** £146,000 a year; 1 June 2023 for 3 years plus 2 optional; extended to 31 May 2028. - **Team:** 6 operatives (5 TUPE transferees, 1 apprentice).
>
> ## Challenge
>
> The council wanted to cut herbicide use, increase biodiversity and keep grass-cutting frequencies without extra cost.
>
> ## What we did Re-planned cutting rounds (saving about 11% of mileage); introduced no-mow zones and wildflower verges; moved to spot treatment of weeds only; ran 5 community planting days.
>
> ## Results
>
> - Herbicide use down 64% by volume between 2022 and 2025. - Wildflower verges extended by 3,100 square metres. - 100% of scheduled cuts completed in 2025/26 (24 formal and 18 amenity cuts per site). - 118 community volunteers took part in planting days. - Winter gritting: 24 call-outs in 2025/26, all completed before 7:00. - 2 complaints about missed cuts in 2025/26, resolved within 3 working days.
>
> Fictional document for a software demo. Not a real company.
> ---
> [E-14] (14-social-value-commitments.md #1) # Social value commitments and delivery record
>
> **Document ref:** HF-SV-14 | **Version:** 2.3 | **Date:** 5 November 2026
>
> ## Delivered in 2025/26 (all contracts) - **Local jobs:** 28 of 33 new hires (85%) lived within 10 miles of the contract site. 6 hires came from the long-term unemployed through a local employment partner (fictional: Fenborough Works Partnership). - **Apprenticeships:** 6 apprenticeship starts since 2022 (2 in 2025/26); 4 completed, 2 in progress. - **Pay:** hourly floor for operatives £13.10 from 1 April 2026. **We are not a Living Wage Foundation accredited employer** and have no application in progress. - **Hours:** 88% of staff are on contracted hours of 16 or more a week; 12 staff (12%) are on zero-hours contracts. - **Volunteering:** 82 staff days in 2025/26 (about 0.8 days per head), including litter picks and a food bank. - **Local spend:** 63% of supplier spend (by value) went to businesses within 40 miles of Fenborough. - **Community grounds work:** 5 community planting days with Tarn Valley Council (fictional) parks, 118 volunteers in total.
>
> ## Commitments for a new contract (offered, not yet delivered) - At least one apprenticeship or work-experience place per £250,000 of annual contract value. - 10 staff volunteering days a year per contract. - Quarterly reporting against a measures framework agreed with the council.
>
> ## Not available - No dedicated social value officer; no measured carbon-saving figure; no veterans' employment programme; no supported-employment partnership.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** matches E-14 and E-22

---

## Row 79 · checker says: supported ✅

**Claim** (draft S09-grounds-brackenholt-town:2.2):

> - Manual handling (grounds and cleaning): 78/78 trained, refresher every 3 years [E-8].

**Evidence it cites (E-8):**

> [E-8] (08-staff-training-matrix.md #1) # Staff training matrix (position at 31 October 2026)
>
> **Document ref:** HF-TRN-08 | **Version:** 2026-10 | **Owner:** Quality, Health and Safety Manager
>
> Headcount at 31 October 2026: 102 (70 cleaning, 16 security, 8 grounds, 8 management and office).
>
> | Course | Applies to | Staff trained / staff in group | Complete | Refresher | |---|---|---|---|---| | Induction (company, site, H&S) | All 102 | 102 / 102 | 100% | on joining | | Manual handling | Cleaning, grounds | 78 / 78 | 100% | 3 years | | COSHH awareness | Cleaning, grounds | 76 / 78 | 97% | 2 years | | Industry cleaning qualification, Level 2 (demo) | Cleaning supervisors | 10 / 10 | 100% | none | | Fire marshal | 1 per site where the client requires one | 22 / 22 | 100% | 3 years | | Emergency first aid at work | at least 1 per site | 28 staff trained | n/a | 3 years | | Safeguarding awareness, level 2 | School and library staff, supervisors | 30 / 32 | 94% | 2 years | | Security licence (SIA-style front line) | Security officers | 16 / 16 | 100% | 3 years (licence renewal) | | Conflict management | Security officers | 16 / 16 | 100% | 2 years | | Lone working | Security, grounds | 24 / 24 | 100% | 2 years | | Chainsaw (competence certificate, demo) | Grounds | 4 / 8 | 50% | 5 years | | Pesticide application certificate (demo) | Grounds | 3 / 8 | 38% | 5 years | | Working at height | Grounds | 8 / 8 | 100% | 3 years | | GDPR and confidentiality | All 102 | 97 / 102 | 95% | annual | | Mental health first aid | 6 staff | 6 trained | n/a | 3 years |
>
> Training budget 2025/26: £37,800 (about £371 per head at 102). Apprenticeships: see HF-SV-14.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** matches E-8

---

## Row 85 · checker says: supported ✅

**Claim** (draft S09-grounds-brackenholt-town:2.3):

> - Account-management meetings comprise weekly meetings for the first 4 weeks after mobilisation, then monthly service-review meetings and a quarterly strategic review; the Operations Director attends the quarterly review [E-29].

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

**Checker's note:** matches E-29

---

## Row 91 · checker says: supported ✅

**Claim** (draft S09-grounds-brackenholt-town:3.1):

> Our standard mobilisation plan includes site surveys and risk assessments in week -5 and issue of draft method statements for client comment prior to start [E-16].

**Evidence it cites (E-16):**

> [E-16] (16-mobilisation-plan.md #1) # Standard mobilisation plan
>
> **Document ref:** HF-MOB-16 | **Version:** 3.0 | **Date:** 10 August 2026
>
> Our standard plan runs for 6 weeks before service start, led by the Operations Director.
>
> | Week | Activity |
>
> |---|---| | -6 | Contract kick-off; confirm specification, access, keys, and client contacts; start TUPE information request | | -5 | Site surveys and risk assessments; draft method statements issued for client comment | | -4 | Recruit or confirm staffing; order equipment and chemicals; DBS and licence checks | | -3 | TUPE consultation meetings; uniforms and ID issued | | -2 | Induction and site training; assets and keys logged; client sign-off of method statements | | -1 | Dry-run shifts with supervisors; out-of-hours contact tested | | 0 | Service start; Operations Director on site for first 3 days | | +1 to +4 | Weekly review meeting with client; first monthly audit at week 4 |
>
> ## Evidence
>
> - **Eastvale Borough Council (fictional) offices and libraries:** mobilised in 5 weeks with 17 TUPE transfers; first-month audit score 88%, reaching 92% by month 3. - **Tarn Valley Council (fictional) parks:** mobilised in 4 weeks, first mowing round completed on day 3. - **Marlowe Fen District Council (fictional) leisure centre:** mobilised in 3 weeks with 6 new security officers licensed before start. - Shortest mobilisation delivered: 3 weeks. We have not mobilised a contract in under 3 weeks.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** matches E-16

---

## Row 97 · checker says: supported ✅

**Claim** (draft S09-grounds-brackenholt-town:4.1):

> Our Tarn Valley Council case study demonstrates our approach in practice: we moved to spot treatment only and reduced herbicide use by 64% by volume between 2022 and 2025 while maintaining cutting schedules and increasing wildflower verges [E-22].

**Evidence it cites (E-22):**

> [E-22] (22-case-study-tarn-valley-parks-grounds.md #1) # Case study: Tarn Valley Council (fictional), parks and open spaces grounds maintenance
>
> **Document ref:** HF-CS-22 | **Date:** 12 October 2026
>
> - **Client:** Tarn Valley Council (fictional), a unitary council. - **Service:** grounds maintenance of 12 parks and 4 cemeteries' grass areas, about 86 hectares. - **Contract:** £146,000 a year; 1 June 2023 for 3 years plus 2 optional; extended to 31 May 2028. - **Team:** 6 operatives (5 TUPE transferees, 1 apprentice).
>
> ## Challenge
>
> The council wanted to cut herbicide use, increase biodiversity and keep grass-cutting frequencies without extra cost.
>
> ## What we did Re-planned cutting rounds (saving about 11% of mileage); introduced no-mow zones and wildflower verges; moved to spot treatment of weeds only; ran 5 community planting days.
>
> ## Results
>
> - Herbicide use down 64% by volume between 2022 and 2025. - Wildflower verges extended by 3,100 square metres. - 100% of scheduled cuts completed in 2025/26 (24 formal and 18 amenity cuts per site). - 118 community volunteers took part in planting days. - Winter gritting: 24 call-outs in 2025/26, all completed before 7:00. - 2 complaints about missed cuts in 2025/26, resolved within 3 working days.
>
> Fictional document for a software demo. Not a real company.

**Checker's note:** matches E-22

---

## Row 103 · checker says: asking the firm is right ✅

**Claim** (draft S01-cleaning-civic-offices-conveniences:3.1):

> Gaps
> - [NEEDS FIRM INPUT: the specific KPI definitions, thresholds and target reporting format required by Section 2.13]
> - [NEEDS FIRM INPUT: any additional sampling sizes or statistical sampling methodology mandated in Section 2.13]

**Evidence:** none cited (this is a request for the firm's input).

**Checker's note:** gap marker appropriate? yes. KPI definitions come from the tender section; appropriate

---

## Row 109 · checker says: asking the firm is right ✅

**Claim** (draft S05-security-council-guarding-patrol:Q16):

> Lessons learned: [NEEDS FIRM INPUT: lessons learned]

**Evidence:** none cited (this is a request for the firm's input).

**Checker's note:** gap marker appropriate? yes. case studies hold no lessons-learned text; appropriate

---

## Row 115 · checker says: asking the firm is right ✅

**Claim** (draft S09-grounds-brackenholt-town:1.3):

> [NEEDS FIRM INPUT: exact number of officers, operatives, supervisors and apprentices to be assigned to this specific contract]
> [NEEDS FIRM INPUT: organisation chart for the proposed contract team]

**Evidence:** none cited (this is a request for the firm's input).

**Checker's note:** gap marker appropriate? yes. per-contract numbers and org chart not in library; appropriate
