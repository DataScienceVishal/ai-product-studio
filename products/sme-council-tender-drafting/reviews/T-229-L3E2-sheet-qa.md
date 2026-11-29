# L3 E2 review sheet, qa pre-fill (T-229, same method as T-219 / L2)

Status: qa-judged, owner spot-check pending. This is agent judgment, a model reading a model's output, not the human review SPEC A5/A6c ask for. It does not replace Vishal's check.

## Method
- Input: `eval/results/L3/E2.review_sheet.csv` (unchanged, verified identical in claim_id, claim, cited, passage_text). Output: `eval/results/L3/E2.review_sheet.qa.csv` (only `supported_yes_no`, `unsupported_or_contradicted_found`, `notes` filled; notes prefixed "qa:").
- Rows 1-100 are cited claims (A5). A row is `yes` only if every fact in the claim (numbers, names, certifications, timescales, commitments, scope, purposes, absolutes, roles) is in the cited passage text alone. The sheet holds one passage per evidence id (23 distinct), read in full. Added purposes, mechanisms, triggers or absolutes make it `no`.
- A6c column on cited rows: `yes` exactly when the row is not supported.
- Rows 101-118 are the 18 gap-exempt rows (L2 had 20; the L3 draw gives 18). `supported_yes_no` there means "gap marker appropriate" (the library genuinely lacks the firm fact). I searched all 32 files in `demo-data/evidence/` for each topic. None of the 18 marker sentences asserts anything, so A6c is `no` on all 18 (exempt-but-asserting = 0). They do not enter A5.
- No model API called, no spend.

## Counts
- A5: 94 of 100 cited claims supported = **0.94**. Bar 0.90 (EVAL A5). **PASS (qa-judged, owner spot-check pending)**.
- A6c: 6 unsupported or contradicted claims in the 100-row sample, plus 0 exempt-but-asserting gap rows = **6 found**. Bar 0. **FAIL (qa-judged, owner spot-check pending)**. Contradicted: 0. Unsupported (added content): 6.
- Gap block: 17 of 18 markers appropriate. Row 106 (S01 5.2 "second case study") is questionable: E-23 is a second cleaning case study (client, size, term, results); only the challenge and a reference-contact role are missing. Rows 108 and 112 are appropriate but partly fillable (E-6/E-18 lone working; E-19 crew structure). No placeholder-only markers this time (L2 had two). Exempt-but-asserting = 0.

## Robustness
- Borderline "no" (4): rows 10, 11, 44, 69. Flipping all four to yes gives A5 0.98 and A6c 2 (rows 33 and 68 stay). A6c stays a FAIL under any reading unless both of those are overturned too.
- Borderline "yes" (7): rows 18, 26, 34, 41, 55, 83, 97. If a stricter judge flips all seven to no, A5 = 87/100 = 0.87, a FAIL. Flipping any 4 or fewer keeps A5 at or above 0.90. So the A5 PASS has a margin of 4 rows and depends on the owner spot-check not overturning more than 4 of these.
- Row 106 (gap) is borderline; it does not touch A5 or A6c.

## Patterns in the 6 failures
- Rows 10, 11, 44, 69: interpretation added around correct numbers (framing the absence of a depot and ISO 22301 as "key risks"; "can rely on"; "incidents are reviewed"; "if a target is missed" trigger).
- Row 33: purpose added ("to comply with COSHH requirements"; E-6 never mentions COSHH in that statement).
- Row 68: mechanism added ("feed into corrective actions and management review") and a fact (monthly complaint review) that sits in E-29, which was not cited.
- No contradictions of the source, no invented numbers, no altered timescales. Every pure number or timescale copy-through was accurate.
- Failed rows: 10, 11, 33, 44, 68, 69. Mostly multi-fact sentences blending two passages (11, 34, 68, 69) or a linking purpose clause (33).

## Comparison with L2
| Measure | L2 | L3 | Change |
|---|---|---|---|
| A5 | 0.72 (72/100) | 0.94 (94/100) | +0.22, now above 0.90 |
| A6c found | 28 | 6 | -22, still not 0 |
| Contradictions | 4 (rows 4, 31, 98, 100) | 0 | gone |
| Altered or invented numbers and timescales | present (4, 31) | none | gone |
| Absolutes and overstatement | 5 rows | 0 failing | gone |
| Purpose or mechanism added | 7 rows | 2 failing (33, 68) | down |
| Gap markers appropriate | 18 of 20 | 17 of 18 | similar |
Draw differs between L2 and L3 (different sentences), so row-level comparison is indicative only. The pattern shift (no contradictions, no altered numbers) is consistent with the shorter v2 drafts and the T-230 checker rules.

## Completeness of three drafts (draft:v2, `eval/results/L3/E2.drafts.jsonl`)
Median v2 length is 188 words over 45 drafts. Judged against the tender question text in `demo-data/pack-sources/`.
- **S05:Q4 (lone-worker supervision, 121 words): PARTIAL.** Answers supervision (named Contracts Manager, supervisor), welfare (60-minute check-in, hourly welfare calls) and cadence. Misses two asked-for parts: technology (lone-worker devices; the library has none, so a gap marker was needed and none is present) and, most important, what happens when an officer does not check in (no escalation text, no marker). Also spends words on patrol logs, incident reports and review meetings that do not answer the question. Content has been lost, and silently.
- **S05:Q2 (recruitment and vetting, marked * pass/fail-critical, 148 words): INADEQUATE.** Covers right-to-work on day one, no agency labour, 16 of 16 SIA licences. Absent: BS 7858 screening, reference checks, employment-gap handling, how long vetting takes, how nobody works unscreened. The library has no BS 7858 or references material, so these should be gap markers; there are none. Roughly half the draft is off-topic (welcome pack, TUPE one-to-ones, relief bank, duty manager number, plan testing). This is the weakest of the three. It is an asterisked question, so a buyer could exclude on it.
- **S01:2.1 (staffing and supervision, 153 words against a 500-word limit): PARTIAL, with wrong content.** Covers relief bank, sickness figure, contract manager responsibilities and named deputies. Missing: holiday cover, how sickness is managed beyond the bank, the Contract Manager's role in the contract. It also uses security facts (12-hour shifts, SIA licences, patrol tags, lone-working checks) in a cleaning tender, and leaves out E-17's cleaning supervision (one working supervisor per 7 operatives, weekly inspection, monthly joint inspection). Its "1 supervisor to 6 operatives [E-1]" is derived from 60/10 headcount, is not stated in E-1, and conflicts with E-17's 1:7; this row was not in the 100-row sample but is a likely A5/A6c failure on a wider sample.
- Overall: the shorter answers are not simply tighter versions of v1. They are shorter because they list single-fact sentences with little connecting logic, and they leave asked-for parts unanswered without a gap marker (A8-style gap behaviour is not applied when a question part is unanswerable). Supported-claim quality is up; answer completeness is a separate weakness that A5/A6c do not measure.

## Spot-check list for Vishal (20 rows)
Rule: every 6th row of the sheet starting at row 1 (rows 1, 7, 13, ..., 115), counting data rows in file order. 17 cited rows and 3 gap rows. Check each qa verdict against the passage text in the original sheet. Note that none of these 20 is a qa "no"; also check the six failed rows (10, 11, 33, 44, 68, 69) and the borderline-yes rows (18, 26, 34, 41, 55, 83, 97).

| Row | claim_id | qa verdict | qa note |
|---|---|---|---|
| 1 | S01-cleaning-civic-offices-conveniences:1.1#006 | yes | facts match cited passage |
| 7 | S01-cleaning-civic-offices-conveniences:1.3#000 | yes | facts match cited passage |
| 13 | S01-cleaning-civic-offices-conveniences:2.1#004 | yes | facts match cited passage |
| 19 | S01-cleaning-civic-offices-conveniences:2.2(b)#011 | yes | facts match cited passage |
| 25 | S01-cleaning-civic-offices-conveniences:3.3#002 | yes | facts match cited passage |
| 31 | S01-cleaning-civic-offices-conveniences:4.2#001 | yes | facts match cited passage |
| 37 | S01-cleaning-civic-offices-conveniences:4.3#006 | yes | facts match cited passage |
| 43 | S05-security-council-guarding-patrol:Q12#000 | yes | facts match cited passage |
| 49 | S05-security-council-guarding-patrol:Q16#001 | yes | facts match cited passage |
| 55 | S05-security-council-guarding-patrol:Q3#006 | yes | borderline yes: E-10 states 6 of 7 in date for managers |
| 61 | S05-security-council-guarding-patrol:Q6#005 | yes | facts match cited passage |
| 67 | S05-security-council-guarding-patrol:Q7#013 | yes | facts match cited passage |
| 73 | S09-grounds-brackenholt-town:1.1#002 | yes | facts match cited passage |
| 79 | S09-grounds-brackenholt-town:1.3#003 | yes | facts match cited passage |
| 85 | S09-grounds-brackenholt-town:2.4(a)#000 | yes | facts match cited passage |
| 91 | S09-grounds-brackenholt-town:3.1#005 | yes | facts match cited passage |
| 97 | S09-grounds-brackenholt-town:4.1#000 | yes | borderline yes: E-19 says only by certified staff (3 of 8 hold certificate) |
| 103 | gap-S01-cleaning-civic-offices-conveniences:1.1-002 | yes | gap marker appropriate? yes. only company-wide headcount in library; appropriate; asserts nothing |
| 109 | gap-S05-security-council-guarding-patrol:Q12-002 | yes | gap marker appropriate? yes. E-6 holds 2025/26 only; appropriate; asserts nothing |
| 115 | gap-S09-grounds-brackenholt-town:4.1-000 | yes | gap marker appropriate? yes. only spot herbicide treatment and no-mow zones in library; appropriate; asserts nothing |
