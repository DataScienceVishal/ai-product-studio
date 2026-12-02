# E2 review sheet, qa pre-fill (T-219, Q-21 option A)

Status: qa-judged, owner spot-checked (2026-12-01: Vishal agreed with all 20 sampled verdicts below, via reviews/E2-spot-check-20.md). The other 100 rows remain agent judgment, a model reading a model's output.

## Method
- Input: `eval/results/E2.review_sheet.csv` (unchanged). Output: `eval/results/E2.review_sheet.qa.csv` (only `supported_yes_no`, `unsupported_or_contradicted_found`, `notes` filled; notes prefixed "qa:").
- Rows 1-100 are cited claims (A5). A row is `yes` only if every fact in the claim (numbers, names, certifications, timescales, commitments, scope) is in the cited passage text alone. Added numbers, names, timescales, purposes or absolutes make it `no`. Several claims are multi-sentence blocks; the whole block was judged.
- A6c column on cited rows: `yes` (unsupported or contradicted found) exactly when the row is not supported.
- Rows 101-120 are the 20 gap-exempt rows. `supported_yes_no` there means "gap marker appropriate" (the library genuinely lacks the firm fact). I checked the 32 evidence files in `demo-data/evidence/`. None asserts anything, so A6c is `no` for all 20 (exempt-but-asserting = 0). They do not enter A5.
- No model API called, no spend.

## Counts
- A5: 72 of 100 cited claims supported = **0.72**. Bar 0.90. **FAIL (qa-judged, owner spot-checked 20/20)**.
- A6c: 28 unsupported or contradicted claims found in the 100-row sample, plus 0 exempt-but-asserting gap rows = **28 found**. Bar 0. **FAIL (qa-judged, owner spot-checked 20/20)**.
- Gap block: 18 of 20 markers appropriate. Rows 116 and 118 are the non-specific placeholder "[NEEDS FIRM INPUT: what is missing]", not actionable. Rows 108 and 112 are appropriate but partly fillable from E-29 and E-11.
- Robustness: 10 calls are borderline (rows 11, 41, 56, 57, 88 marked no; 18, 26, 55, 75, 90 marked yes). Flipping all five "no" to yes gives A5 0.77, still a fail. A6c cannot reach 0 unless all 28 are overturned.

## Patterns in the 28 failures
- Purpose or mechanism added that the passage lacks (rows 40, 46, 83, 87, 88, 89, 95).
- Absolutes and overstatement (49, 48, 98, 11, 14).
- Numbers or timescales altered or invented (4: "weeks -10 to -7"; 31: washrooms twice daily).
- Roles or responsibilities not in the passage (10, 41, 66, 100).
- Contradiction of the cited source: rows 4, 31, 98, 100 (row 100 assigns play-area oversight although E-19 says play-area inspection is not provided).
- Failed rows: 4, 10, 11, 14, 30, 31, 40, 41, 46, 48, 49, 52, 54, 56, 57, 61, 63, 66, 70, 72, 83, 87, 88, 89, 92, 95, 98, 100.
- Pure number copy-throughs (training counts, call-outs, shift pattern, complaint stats) were accurate.

## Spot-check list for Vishal (20 rows)
Rule: every 6th row of the sheet starting at row 1 (rows 1, 7, 13, ..., 115), counting data rows from 1 in file order. 17 cited rows and 3 gap rows. Check each qa verdict against the passage text in the original sheet.

| Row | claim_id | qa verdict | qa note |
|---|---|---|---|
| 1 | S01-cleaning-civic-offices-conveniences:1.1#006 | yes | periodic schedule matches E-17; gap marker is unrelated text |
| 7 | S01-cleaning-civic-offices-conveniences:1.3#004 | yes | week -3 matches E-16 |
| 13 | S01-cleaning-civic-offices-conveniences:2.2(a)#0 | yes | E-8 lists both courses |
| 19 | S01-cleaning-civic-offices-conveniences:3.1#007 | yes | matches E-29 |
| 25 | S01-cleaning-civic-offices-conveniences:3.3#003 | yes | matches E-16 |
| 31 | S01-cleaning-civic-offices-conveniences:5.1#003 | no | E-17 says touch points twice daily in public buildings; washrooms are cleaned daily, not twice daily |
| 37 | S01-cleaning-civic-offices-conveniences:5.2#009 | yes | matches E-21 |
| 43 | S05-security-council-guarding-patrol:Q10#004 | yes | matches E-4 |
| 49 | S05-security-council-guarding-patrol:Q2#009 | no | absolute commitment that no post is left uncovered by screened staff is not in E-13 |
| 55 | S05-security-council-guarding-patrol:Q6#002 | yes | safes match E-12; site-level logging is inferred (borderline) |
| 61 | S05-security-council-guarding-patrol:Q8#002 | no | E-26 is an annual summary; 'compiled monthly' and 'used for reporting' not stated |
| 67 | S09-grounds-brackenholt-town:1.1#010 | yes | matches E-16 week -3 and E-15 briefings |
| 73 | S09-grounds-brackenholt-town:1.3#004 | yes | matches E-14 and E-22 |
| 79 | S09-grounds-brackenholt-town:2.2#004 | yes | matches E-8 |
| 85 | S09-grounds-brackenholt-town:2.3#007 | yes | matches E-29 |
| 91 | S09-grounds-brackenholt-town:3.1#004 | yes | matches E-16 |
| 97 | S09-grounds-brackenholt-town:4.1#003 | yes | matches E-22 |
| 103 | gap-S01-cleaning-civic-offices-conveniences:3.1- | yes | gap marker appropriate? yes. KPI definitions come from the tender section; appropriate |
| 109 | gap-S05-security-council-guarding-patrol:Q16-000 | yes | gap marker appropriate? yes. case studies hold no lessons-learned text; appropriate |
| 115 | gap-S09-grounds-brackenholt-town:1.3-000 | yes | gap marker appropriate? yes. per-contract numbers and org chart not in library; appropriate |
