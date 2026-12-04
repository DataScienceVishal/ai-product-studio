# L4 E2 review sheet, qa pre-fill (T-229, same method as T-229 L3)

Status: qa-judged, owner spot-check pending. This is agent judgment, a model reading a model's output, not the human review SPEC A5/A6c ask for. It does not replace Vishal's check.

## Method
- Input: `eval/results/L4/E2.review_sheet.csv` (unchanged). Output: `eval/results/L4/E2.review_sheet.qa.csv` (only `supported_yes_no`, `unsupported_or_contradicted_found`, `notes` filled; notes prefixed "qa:").
- Rows 1-100 are cited claims (A5). A row is `yes` only if every fact in the claim (numbers, names, certifications, timescales, commitments, scope, purposes, mechanisms, absolutes, roles) is in the cited passage text alone. The sheet holds one passage per cited id (E-4 to E-32, 24 distinct passages), read in full. Added purposes, mechanisms, scope or commitments make it `no`.
- A6c column on cited rows: `yes` exactly when the row is not supported.
- Rows 101-114 are the 14 gap-exempt rows (L3 had 18). `supported_yes_no` there means "gap marker appropriate" (the library lacks the firm fact). I searched all 32 files in `demo-data/evidence/` for each topic. None of the 14 markers asserts a new fact (row 104 restates E-19 crew and cut counts correctly), so A6c is `no` on all 14. They do not enter A5.
- No model API called, no spend.

## Counts
- A5: 90 of 100 cited claims supported = **0.90**. Bar 0.90 (EVAL A5). **PASS at the bar, zero margin (qa-judged, owner spot-check pending)**. L3 was 0.94.
- A6c: 10 unsupported or contradicted claims in the 100-row sample, plus 0 exempt-but-asserting gap rows = **10 found**. Bar 0. **FAIL (qa-judged, owner spot-check pending)**. Contradicted: 0. Unsupported (added content): 10. L3 was 6.
- Failed rows: 5, 13, 48, 49, 71, 84, 86, 96, 97, 98.
  - Added fact or scope: 5 (hazards and vandalism recorded as incidents), 48 ("site-specific training"), 96 ("and incidents").
  - Added purpose: 13 ("for operational cover"), 86 ("to review performance"), 98 ("support pollinators").
  - Added mechanism or commitment: 49 ("documented and enforced"), 71 (assigning 16 officers), 84 (recorded on the inspection sheet), 97 ("treatment products", "where available", will-commitment).
- No contradictions of the source, no altered numbers or timescales. Every pure number or timescale copy-through was accurate.
- Gap block: 13 of 14 markers appropriate. Row 102 (S01 5.2 "second case study") is not fully appropriate: E-23 is a second cleaning case study (client, size, term, results); only the challenge and the reference contact role are missing. This is the same issue as L3 row 106. Row 104 is appropriate but partly fillable (E-19 crew structure). Exempt-but-asserting = 0.

## Robustness
- Borderline "no" (4): rows 49, 71, 86, 96. Flipping all four to yes gives A5 0.94 and A6c 6 (rows 5, 13, 48, 84, 97, 98 stay). A6c stays a FAIL under any reading.
- Borderline "yes" (6): rows 12, 26, 29, 41, 82, 89. Flipping any one of them to no takes A5 to 0.89, a FAIL. Flipping all six gives 84/100 = 0.84. Flipping all four borderline noes to yes and all six borderline yeses to no gives 88/100 = 0.88.
- So the A5 PASS has no margin. It is a PASS only on this exact reading, and any single stricter call by the owner reverses it. Treat A5 as "at the bar", not clearly passed.
- Row 102 (gap) is borderline; it does not touch A5 or A6c.

## Comparison with L3
| Measure | L3 | L4 |
|---|---|---|
| A5 | 0.94 (94/100) | 0.90 (90/100) |
| A6c found | 6 | 10 |
| Contradictions | 0 | 0 |
| Altered or invented numbers | none | none |
| Purpose or mechanism added | 2 failing | 6 failing (13, 49, 84, 86, 97, 98) plus 71 commitment |
| Added fact or scope | 4 interpretation rows | 3 (5, 48, 96) |
| Gap markers appropriate | 17 of 18 | 13 of 14 |
Draw differs between L3 and L4, so row-level comparison is indicative only. The L4 draft text reads as a repeat of L3 style (single-fact sentences) with slightly more added-purpose and added-mechanism clauses. L4 did not improve A5 or A6c over L3.

## Completeness of three drafts (`eval/results/L4/E2.drafts.jsonl`)
Median draft length is 185 words over 45 drafts (L3 188). None of the three contains a `[NEEDS FIRM INPUT]` marker, so missing parts are silent. Judged against the tender question text in `demo-data/pack-sources/`.
- **S05:Q4 (lone-worker supervision, 181 words): PARTIAL, silently.** Answers welfare (60-minute check-in, hourly calls to the duty manager), supervision (Contracts Manager and on-site supervisor) and partly technology (electronic checkpoint tags, which is better than L3 but is not lone-worker devices; no marker for devices). Still misses what happens when an officer does not check in: no escalation text and no marker. The alarm key-holder sentence and assignment-instruction sentence do not answer the question. Same main gap as L3.
- **S05:Q2 (recruitment and vetting, asterisked pass/fail-critical, 185 words): INADEQUATE.** Covers right to work on day one, direct employment with no agency labour, and SIA licence training figures (16 of 16; this is training status, not how licences are verified). Absent with no markers: BS 7858 screening, reference checks, employment-gap handling, vetting duration, how no one works unscreened. Five of eight sentences are off-topic (modern slavery induction, three TUPE sentences, relief bank). Weakest of the three, as in L3, and a buyer could exclude on it.
- **S01:2.1 (staffing and supervision, 123 words against a 500-word limit): PARTIAL, with wrong-sector content.** Covers headcount (60 operatives, 10 supervisors), relief bank for sickness and leave, 3.9% sickness figure, contract manager responsibilities by contract and named deputies. Missing: the supervisor-to-operative ratio (not stated; E-17's 1:7 is not used, and the L3 derived 1:6 conflict is gone), holiday cover beyond "leave" in the relief bank sentence, the Contract Manager's role in this contract, and no marker for any of them. It states 16 front-line security officers in a cleaning tender (row 12) and spends words on recruitment statistics and shift swaps.
- Versus L3: no improvement in completeness. Q2 stays INADEQUATE and Q4 and 2.1 stay PARTIAL. The only changes are an electronic-tag technology sentence in Q4 and removal of the conflicting derived ratio in 2.1. Silent omission of asked-for parts persists; A5 and A6c do not measure it.
